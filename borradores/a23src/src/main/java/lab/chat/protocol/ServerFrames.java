package lab.chat.protocol;

import java.time.Instant;
import java.util.List;
import java.util.UUID;

/** Lo que manda el servidor. El campo type va primero en el JSON y el cliente decide por él. */
public final class ServerFrames {

    private ServerFrames() {
    }

    public record Welcome(String type, String pod) {
        public Welcome(String pod) {
            this("welcome", pod);
        }
    }

    /** Enviado: el mensaje ya está guardado. Primer tilde. */
    public record Sent(String type, UUID id, long seq) {
        public Sent(UUID id, long seq) {
            this("sent", id, seq);
        }
    }

    public record Message(String type, long seq, UUID id, String from, String text, Instant at) {
        public Message(long seq, UUID id, String from, String text, Instant at) {
            this("message", seq, id, from, text, at);
        }
    }

    /** state: delivered (segundo tilde) o read. */
    public record Receipt(String type, String state, List<UUID> ids) {
        public Receipt(String state, List<UUID> ids) {
            this("receipt", state, ids);
        }
    }

    public record Presence(String type, String user, boolean online, Instant lastSeen) {
        public Presence(String user, boolean online, Instant lastSeen) {
            this("presence", user, online, lastSeen);
        }
    }

    /** El pod se va: vuelve a conectarte dentro de afterMs. */
    public record Reconnect(String type, long afterMs) {
        public Reconnect(long afterMs) {
            this("reconnect", afterMs);
        }
    }

    public record Error(String type, String code, UUID id) {
        public Error(String code, UUID id) {
            this("error", code, id);
        }
    }
}
