package lab.docs.session;

import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.ArrayBlockingQueue;
import java.util.concurrent.BlockingQueue;
import java.util.concurrent.Executor;

import lab.docs.log.Revision;
import lab.docs.log.RevisionLog;
import lab.docs.snapshot.History;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/**
 * Un documento, un hilo. Nadie más toca head ni text, así que no hay candado: los demás solo dejan mensajes
 * en el buzón. Lo que se juntó mientras se escribía el lote anterior entra junto en el siguiente COMMIT.
 */
final class DocActor implements Runnable {

    enum Offer {
        QUEUED, FULL, CLOSED
    }

    static final int MAILBOX = 1_000;
    static final int BATCH = 100;

    private static final Logger log = LoggerFactory.getLogger(DocActor.class);
    private static final Object WAKE = new Object();

    record Env(Processor processor, RevisionLog revisions, History history, Bus bus, String nodeId,
               Executor snapshots) {
    }

    private final UUID doc;
    private final Env env;
    private final Runnable unregister;
    private final BlockingQueue<Object> mailbox = new ArrayBlockingQueue<>(MAILBOX);
    private boolean closed;                       // protegido por synchronized
    private long epoch;
    private long head;
    private String text;

    DocActor(UUID doc, Env env, Runnable unregister) {
        this.doc = doc;
        this.env = env;
        this.unregister = unregister;
    }

    /** No bloquea nunca. Con el buzón lleno el cambio se descarta y el cliente lo reenvía. */
    synchronized Offer offer(OpRequest r) {
        if (closed) {
            return Offer.CLOSED;
        }
        return mailbox.offer(r) ? Offer.QUEUED : Offer.FULL;
    }

    synchronized void close() {
        if (!closed) {
            closed = true;
            mailbox.offer(WAKE);                  // si está lleno, el actor no está esperando
        }
    }

    private synchronized boolean isClosed() {
        return closed;
    }

    @Override
    public void run() {
        List<OpRequest> batch = new ArrayList<>();
        try {
            if (open()) {
                while (!isClosed()) {
                    take(batch);
                    if (isClosed() || !commit(batch)) {
                        break;
                    }
                    batch.clear();
                }
            }
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        } catch (RuntimeException e) {
            log.warn("actor de {} detenido: {}", doc, e.toString());   // el log dice qué quedó escrito
            batch.clear();
        } finally {
            close();
            unregister.run();
            resend(batch);
        }
    }

    private boolean open() {
        var claimed = env.revisions().claim(doc);
        if (claimed.isEmpty()) {
            return false;
        }
        History.State state = env.history().load(doc);
        epoch = claimed.get().epoch();
        head = state.rev();
        text = state.text();
        log.info("dueño de {} con época {} en la revisión {}", doc, epoch, head);
        return true;
    }

    /** Espera el primero y se lleva lo que ya esté en la cola. */
    private void take(List<OpRequest> batch) throws InterruptedException {
        Object first = mailbox.take();
        if (first instanceof OpRequest r) {
            batch.add(r);
        }
        while (batch.size() < BATCH && mailbox.peek() instanceof OpRequest r) {
            mailbox.remove();
            batch.add(r);
        }
    }

    /** Procesa el lote, lo escribe en una sola transacción y recién entonces avisa. */
    private boolean commit(List<OpRequest> batch) {
        List<Revision> accepted = new ArrayList<>();
        List<Runnable> notices = new ArrayList<>();
        long next = head;
        String draft = text;
        boolean snapshot = false;
        for (OpRequest r : batch) {
            switch (env.processor().process(r, next, draft, accepted)) {
                case Processor.Duplicate d -> notices.add(() -> env.bus().revision(doc, d.revision()));
                case Processor.Rejected x -> notices.add(() -> env.bus().reject(r, x.type(), x.reason()));
                case Processor.Accepted a -> {
                    accepted.add(a.revision());
                    next = a.revision().rev();
                    draft = a.text();
                    snapshot |= env.history().due(next);
                }
            }
        }
        if (!accepted.isEmpty() && !env.revisions().append(doc, epoch, accepted)) {
            log.warn("época vieja: {} ya no es mío (tenía {}); reenvío {} cambios", doc, epoch, batch.size());
            return false;
        }
        head = next;
        text = draft;
        accepted.forEach(r -> env.bus().revision(doc, r));
        notices.forEach(Runnable::run);
        if (snapshot) {
            var state = new History.State(head, text);     // inmutable: otro hilo la puede escribir
            env.snapshots().execute(() -> env.history().save(doc, state));
        }
        return true;
    }

    /** Lo que no se procesó vuelve a entrar por el ruteo, hacia quien sea el dueño ahora. */
    private void resend(List<OpRequest> batch) {
        List<Object> rest = new ArrayList<>(batch);
        mailbox.drainTo(rest);
        for (Object o : rest) {
            if (o instanceof OpRequest r) {
                env.bus().toNode(env.nodeId(), r);
            }
        }
    }
}
