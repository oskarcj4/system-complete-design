package lab.chat.mail;

import java.sql.Timestamp;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Repository;
import org.springframework.transaction.annotation.Transactional;

import lab.chat.protocol.ServerFrames.Message;

/** El buzón: todo lo que tiene que sobrevivir a un pod está aquí, en PostgreSQL. */
@Repository
public class Mailbox {

    /** El resultado de guardar: el número del mensaje, y si ya estaba guardado de un intento anterior. */
    public record Stored(long seq, boolean duplicate) {
    }

    public record Changed(String sender, UUID id) {
    }

    public record Status(UUID id, boolean delivered, boolean read) {
    }

    private final JdbcClient jdbc;

    public Mailbox(JdbcClient jdbc) {
        this.jdbc = jdbc;
    }

    @Transactional
    public Stored store(String sender, UUID id, String recipient, String body) {
        // Primero el contador: el UPDATE bloquea la fila hasta el COMMIT. Dos envíos a la misma persona
        // hacen fila aquí, así que los seq se confirman en orden y nunca aparece el 42 antes que el 41.
        long seq = jdbc.sql("""
                INSERT INTO mailbox_counters AS c (recipient, last_seq) VALUES (:to, 1)
                ON CONFLICT (recipient) DO UPDATE SET last_seq = c.last_seq + 1
                RETURNING last_seq""")
                .param("to", recipient).query(Long.class).single();
        Optional<Long> before = jdbc.sql("SELECT seq FROM messages WHERE sender = :from AND id = :id")
                .param("from", sender).param("id", id).query(Long.class).optional();
        if (before.isPresent()) {
            // Un reintento del cliente. Se devuelve el número original y el contador no avanza.
            jdbc.sql("UPDATE mailbox_counters SET last_seq = last_seq - 1 WHERE recipient = :to")
                    .param("to", recipient).update();
            return new Stored(before.get(), true);
        }
        jdbc.sql("""
                INSERT INTO messages (sender, id, recipient, seq, body)
                VALUES (:from, :id, :to, :seq, :body)""")
                .param("from", sender).param("id", id).param("to", recipient)
                .param("seq", seq).param("body", body).update();
        return new Stored(seq, false);
    }

    public List<Message> pendingAfter(String recipient, long afterSeq, int limit) {
        return jdbc.sql("""
                SELECT seq, id, sender, body, created_at FROM messages
                WHERE recipient = :to AND delivered_at IS NULL AND seq > :after
                ORDER BY seq LIMIT :limit""")
                .param("to", recipient).param("after", afterSeq).param("limit", limit)
                .query((rs, n) -> new Message(rs.getLong("seq"), rs.getObject("id", UUID.class),
                        rs.getString("sender"), rs.getString("body"),
                        rs.getObject("created_at", Timestamp.class).toInstant()))
                .list();
    }

    /** De estas personas, las que tienen algo sin confirmar. */
    public List<String> withPending(List<String> users) {
        if (users.isEmpty()) {
            return List.of();
        }
        return jdbc.sql("SELECT DISTINCT recipient FROM messages WHERE delivered_at IS NULL AND recipient IN (:users)")
                .param("users", users).query(String.class).list();
    }

    /** Ack acumulativo: confirma todo hasta seq y devuelve solo lo que cambió ahora. */
    public List<Changed> markDelivered(String recipient, long upToSeq) {
        return jdbc.sql("""
                UPDATE messages SET delivered_at = now()
                WHERE recipient = :to AND seq <= :seq AND delivered_at IS NULL
                RETURNING sender, id""")
                .param("to", recipient).param("seq", upToSeq)
                .query((rs, n) -> new Changed(rs.getString("sender"), rs.getObject("id", UUID.class)))
                .list();
    }

    /** Leído implica entregado: por eso completa delivered_at si faltaba. */
    public List<Changed> markRead(String recipient, String sender, long upToSeq) {
        return jdbc.sql("""
                UPDATE messages SET read_at = now(), delivered_at = coalesce(delivered_at, now())
                WHERE recipient = :to AND sender = :from AND seq <= :seq AND read_at IS NULL
                RETURNING sender, id""")
                .param("to", recipient).param("from", sender).param("seq", upToSeq)
                .query((rs, n) -> new Changed(rs.getString("sender"), rs.getObject("id", UUID.class)))
                .list();
    }

    public List<Status> statusOf(String sender, List<UUID> ids) {
        if (ids.isEmpty()) {
            return List.of();
        }
        return jdbc.sql("""
                SELECT id, delivered_at IS NOT NULL AS delivered, read_at IS NOT NULL AS read
                FROM messages WHERE sender = :from AND id IN (:ids)""")
                .param("from", sender).param("ids", ids)
                .query((rs, n) -> new Status(rs.getObject("id", UUID.class), rs.getBoolean("delivered"),
                        rs.getBoolean("read")))
                .list();
    }
}
