package lab.chat.session;

import java.io.IOException;
import java.time.Duration;
import java.util.List;
import java.util.concurrent.locks.ReentrantLock;
import java.util.function.LongFunction;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.web.socket.CloseStatus;
import org.springframework.web.socket.TextMessage;
import org.springframework.web.socket.WebSocketSession;

import tools.jackson.databind.json.JsonMapper;

import lab.chat.protocol.ServerFrames.Message;

/**
 * Una conexión abierta. Un WebSocketSession no admite dos escrituras a la vez y aquí escriben varios hilos:
 * el de la conexión, el del suscriptor de Redis y el del reenvío. Un lock por conexión los pone en fila.
 */
public class ClientSession {

    private static final Logger log = LoggerFactory.getLogger(ClientSession.class);

    private final String user;
    private final long epoch;
    private final WebSocketSession socket;
    private final JsonMapper json;
    private final LongFunction<List<Message>> pendingAfter;
    private final ReentrantLock lock = new ReentrantLock();

    /** El último seq escrito en esta conexión y cuándo. Solo se tocan con el lock tomado. */
    private long cursor;
    private long lastDeliveryNanos = System.nanoTime();

    public ClientSession(String user, long epoch, WebSocketSession socket, JsonMapper json,
            LongFunction<List<Message>> pendingAfter) {
        this.user = user;
        this.epoch = epoch;
        this.socket = socket;
        this.json = json;
        this.pendingAfter = pendingAfter;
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
        lock.lock();
        try {
            write(frame);
        } finally {
            lock.unlock();
        }
    }

    /** Escribe, en orden, lo que hay en el buzón después del cursor. */
    public void drain() {
        lock.lock();
        try {
            drainLocked();
        } finally {
            lock.unlock();
        }
    }

    /** Si hace rato que no sale nada y sigue habiendo pendientes, el ack se perdió: se empieza de nuevo. */
    public void redeliverIfQuiet(Duration quiet) {
        lock.lock();
        try {
            if (System.nanoTime() - lastDeliveryNanos >= quiet.toNanos()) {
                cursor = 0;
                drainLocked();
            }
        } finally {
            lock.unlock();
        }
    }

    public void close(CloseStatus status) {
        try {
            socket.close(status);
        } catch (IOException e) {
            log.debug("al cerrar {}: {}", user, e.toString());
        }
    }

    private void drainLocked() {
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
        if (!socket.isOpen()) {
            return false;
        }
        try {
            socket.sendMessage(new TextMessage(json.writeValueAsString(frame)));
            return true;
        } catch (IOException | IllegalStateException e) {
            // No se reintenta: lo que no se confirmó sigue en el buzón para la próxima conexión.
            log.warn("no se pudo escribir a {}: {}", user, e.toString());
            close(CloseStatus.SERVER_ERROR);
            return false;
        }
    }
}
