package lab.docs.session;

import java.util.List;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.locks.ReentrantLock;

import lab.docs.DocsProps;
import lab.docs.log.RevisionLog;
import lab.docs.snapshot.History;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Component;

/** El dueño, versión directa: el hilo que trae el cambio toma el candado del documento y hace todo. */
@Component
@ConditionalOnProperty(name = "docs.owner", havingValue = "lock", matchIfMissing = true)
public class LockOwners implements Owners {

    private static final Logger log = LoggerFactory.getLogger(LockOwners.class);

    /** El documento en memoria de su dueño. */
    private static final class Session {
        final ReentrantLock lock = new ReentrantLock();
        boolean loaded;
        boolean dead;
        long epoch;
        long head;
        String text;
    }

    private final ConcurrentHashMap<UUID, Session> sessions = new ConcurrentHashMap<>();
    private final Processor processor;
    private final RevisionLog revisions;
    private final History history;
    private final Bus bus;
    private final String nodeId;

    public LockOwners(Processor processor, RevisionLog revisions, History history, Bus bus, DocsProps props) {
        this.processor = processor;
        this.revisions = revisions;
        this.history = history;
        this.bus = bus;
        this.nodeId = props.nodeId();
    }

    @Override
    public void submit(OpRequest r) {
        Session s = sessions.computeIfAbsent(r.doc(), d -> new Session());
        s.lock.lock();
        try {
            if (s.dead) {
                bus.toNode(nodeId, r);   // otro hilo la descartó: vuelve a entrar por el ruteo
                return;
            }
            if (!s.loaded && !open(r.doc(), s)) {
                drop(r.doc(), s);
                return;
            }
            apply(r, s);
        } catch (RuntimeException e) {
            drop(r.doc(), s);            // no se sabe qué quedó escrito: se recarga del log
            throw e;
        } finally {
            s.lock.unlock();
        }
    }

    /** Primero la época y después la carga: así nadie escribe entre lo que leo y lo que escribo. */
    private boolean open(UUID doc, Session s) {
        var head = revisions.claim(doc);
        if (head.isEmpty()) {
            return false;
        }
        History.State state = history.load(doc);
        s.epoch = head.get().epoch();
        s.head = state.rev();
        s.text = state.text();
        s.loaded = true;
        log.info("dueño de {} con época {} en la revisión {}", doc, s.epoch, s.head);
        return true;
    }

    private void apply(OpRequest r, Session s) {
        switch (processor.process(r, s.head, s.text, List.of())) {
            case Processor.Duplicate d -> bus.revision(r.doc(), d.revision());
            case Processor.Rejected x -> bus.reject(r, x.type(), x.reason());
            case Processor.Accepted a -> {
                if (!revisions.append(r.doc(), s.epoch, List.of(a.revision()))) {
                    log.warn("época vieja: {} ya no es mío (tenía {}); reenvío el cambio", r.doc(), s.epoch);
                    drop(r.doc(), s);
                    bus.toNode(nodeId, r);
                    return;
                }
                s.head = a.revision().rev();
                s.text = a.text();
                bus.revision(r.doc(), a.revision());   // solo después de guardar
                if (history.due(s.head)) {
                    history.save(r.doc(), new History.State(s.head, s.text));
                }
            }
        }
    }

    private void drop(UUID doc, Session s) {
        s.dead = true;
        sessions.remove(doc, s);
    }

    @Override
    public void forget(UUID doc) {
        sessions.remove(doc);
    }

    @Override
    public Set<UUID> held() {
        return Set.copyOf(sessions.keySet());
    }
}
