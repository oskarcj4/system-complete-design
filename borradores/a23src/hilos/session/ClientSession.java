package lab.chat.session;

import java.io.IOException;
import java.time.Duration;
import java.util.List;
import java.util.concurrent.ArrayBlockingQueue;
import java.util.concurrent.BlockingQueue;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.function.LongFunction;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.web.socket.CloseStatus;
import org.springframework.web.socket.TextMessage;
import org.springframework.web.socket.WebSocketSession;

import tools.jackson.databind.json.JsonMapper;

import lab.chat.protocol.ServerFrames.Message;

/**
 * La misma conexión, con un solo escritor: un hilo virtual que toma tareas de una cola acotada.
 * Quien quiere escribir deja la tarea y sigue. Un cliente lento solo frena a su propio hilo.
 */
public class ClientSession {

    private static final Logger log = LoggerFactory.getLogger(ClientSession.class);
    private static final int QUEUE = 1000;

    private final String user;
    private final long epoch;
    private final WebSocketSession socket;
    private final JsonMapper json;
    private final LongFunction<List<Message>> pendingAfter;
    private final BlockingQueue<Runnable> tasks = new ArrayBlockingQueue<>(QUEUE);
    /** Mil avisos seguidos son un solo drain: basta con que haya uno en la cola. */
    private final AtomicBoolean drainQueued = new AtomicBoolean();
    private final Thread writer;
    private volatile boolean closed;

    /** Solo los toca el hilo escritor: no necesitan lock. */
    private long cursor;
    private long lastDeliveryNanos = System.nanoTime();

    public ClientSession(String user, long epoch, WebSocketSession socket, JsonMapper json,
            LongFunction<List<Message>> pendingAfter) {
        this.user = user;
        this.epoch = epoch;
        this.socket = socket;
        this.json = json;
        this.pendingAfter = pendingAfter;
        this.writer = Thread.ofVirtual().name("ws-" + user).start(this::run);
    }

    public String user() {
        return user;
    }

    public long epoch() {
        return epoch;
    }

    public String socketId() {
        return socket.getId();
    }

    public void send(Object frame) {
        enqueue(() -> write(frame));
    }

    public void drain() {
        if (drainQueued.compareAndSet(false, true)) {
            enqueue(() -> {
                drainQueued.set(false);
                drainNow();
            });
        }
    }

    public void redeliverIfQuiet(Duration quiet) {
        enqueue(() -> {
            if (System.nanoTime() - lastDeliveryNanos >= quiet.toNanos()) {
                cursor = 0;
                drainNow();
            }
        });
    }

    public void close(CloseStatus status) {
        closed = true;
        writer.interrupt();
        try {
            socket.close(status);
        } catch (IOException e) {
            log.debug("al cerrar {}: {}", user, e.toString());
        }
    }

    /** Cola llena: el cliente no lee al ritmo que se le escribe. Se corta y el buzón conserva lo suyo. */
    private void enqueue(Runnable task) {
        if (!closed && !tasks.offer(task)) {
            log.warn("{} no lee: se cierra su conexión", user);
            close(CloseStatus.SESSION_NOT_RELIABLE);
        }
    }

    private void run() {
        while (!closed) {
            try {
                tasks.take().run();
            } catch (InterruptedException e) {
                return;
            } catch (RuntimeException e) {
                // Por ejemplo, la base caída al hacer drain: la tarea se pierde y el hilo sigue.
                log.warn("tarea de {} falló: {}", user, e.toString());
            }
        }
    }

    private void drainNow() {
        for (List<Message> batch = pendingAfter.apply(cursor); !batch.isEmpty(); batch = pendingAfter.apply(cursor)) {
            for (Message message : batch) {
                if (!write(message)) {
                    return;
                }
                cursor = message.seq();
                lastDeliveryNanos = System.nanoTime();
            }
        }
    }

    private boolean write(Object frame) {
        if (closed || !socket.isOpen()) {
            return false;
        }
        try {
            socket.sendMessage(new TextMessage(json.writeValueAsString(frame)));
            return true;
        } catch (IOException | IllegalStateException e) {
            log.warn("no se pudo escribir a {}: {}", user, e.toString());
            close(CloseStatus.SERVER_ERROR);
            return false;
        }
    }
}
