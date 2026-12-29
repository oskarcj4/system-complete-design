package lab.chat.store;

import java.time.Duration;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Repository;
import org.springframework.transaction.support.TransactionTemplate;

/** Todo el SQL del chat. Ningún método deja una conexión tomada al terminar. */
@Repository
public class ConversationStore {

    private static final String MESSAGE_COLUMNS =
            "id, role, content, status, reply_to, prompt_tokens, completion_tokens";

    private final JdbcClient jdbc;
    private final TransactionTemplate tx;

    public ConversationStore(JdbcClient jdbc, TransactionTemplate tx) {
        this.jdbc = jdbc;
        this.tx = tx;
    }

    public UUID create() {
        UUID id = UUID.randomUUID();
        jdbc.sql("INSERT INTO conversations (id) VALUES (?)").param(id).update();
        return id;
    }

    public List<ConversationRow> list() {
        return jdbc.sql("""
                        SELECT id, title, summary, summary_upto FROM conversations
                        ORDER BY updated_at DESC LIMIT 50""")
                .query(ConversationRow.class).list();
    }

    public Optional<ConversationRow> find(UUID id) {
        return jdbc.sql("SELECT id, title, summary, summary_upto FROM conversations WHERE id = ?")
                .param(id).query(ConversationRow.class).optional();
    }

    public List<MessageRow> messages(UUID conversation) {
        return jdbc.sql("SELECT " + MESSAGE_COLUMNS + " FROM messages WHERE conversation_id = ? ORDER BY id")
                .param(conversation).query(MessageRow.class).list();
    }

    /**
     * La primera transacción del turno: guarda la pregunta y deja la respuesta en 'generating'.
     * Termina antes de llamar al modelo.
     */
    public BeginResult begin(UUID conversation, UUID clientKey, String content) {
        return tx.execute(status -> {
            Optional<Long> userId = jdbc.sql("""
                            INSERT INTO messages (conversation_id, role, content, status, client_key)
                            VALUES (?, 'user', ?, 'complete', ?)
                            ON CONFLICT (conversation_id, client_key) WHERE client_key IS NOT NULL DO NOTHING
                            RETURNING id""")
                    .params(conversation, content, clientKey)
                    .query(Long.class).optional();
            if (userId.isEmpty()) {
                return duplicate(conversation, clientKey);
            }
            Optional<Long> assistantId = jdbc.sql("""
                            INSERT INTO messages (conversation_id, role, content, status, reply_to)
                            VALUES (?, 'assistant', '', 'generating', ?)
                            ON CONFLICT (conversation_id) WHERE status = 'generating' DO NOTHING
                            RETURNING id""")
                    .params(conversation, userId.get())
                    .query(Long.class).optional();
            if (assistantId.isEmpty()) {
                status.setRollbackOnly();   // la pregunta tampoco se guarda
                return new BeginResult.Busy();
            }
            return new BeginResult.Started(userId.get(), assistantId.get());
        });
    }

    private BeginResult duplicate(UUID conversation, UUID clientKey) {
        MessageRow user = jdbc.sql("SELECT " + MESSAGE_COLUMNS
                        + " FROM messages WHERE conversation_id = ? AND client_key = ?")
                .params(conversation, clientKey).query(MessageRow.class).single();
        MessageRow assistant = jdbc.sql("SELECT " + MESSAGE_COLUMNS + " FROM messages WHERE reply_to = ?")
                .param(user.id()).query(MessageRow.class).single();
        return new BeginResult.Duplicate(user, assistant);
    }

    /** Guarda lo generado hasta ahora. También sirve de señal de vida. */
    public void flush(long assistantId, String content) {
        jdbc.sql("UPDATE messages SET content = ?, updated_at = now() WHERE id = ? AND status = 'generating'")
                .params(content, assistantId).update();
    }

    /** Cierra la respuesta. Devuelve false si otro ya la había cerrado. */
    public boolean finish(long assistantId, String status, String content,
                          Integer promptTokens, Integer completionTokens) {
        return tx.execute(t -> {
            Optional<UUID> conversation = jdbc.sql("""
                            UPDATE messages SET status = ?, content = ?, prompt_tokens = ?,
                                   completion_tokens = ?, updated_at = now()
                            WHERE id = ? AND status = 'generating'
                            RETURNING conversation_id""")
                    .params(status, content, promptTokens, completionTokens, assistantId)
                    .query(UUID.class).optional();
            conversation.ifPresent(id ->
                    jdbc.sql("UPDATE conversations SET updated_at = now() WHERE id = ?").param(id).update());
            return conversation.isPresent();
        });
    }

    /** Respuestas que quedaron en 'generating' porque el proceso que las escribía murió. */
    public int sweep(Duration staleAfter) {
        return jdbc.sql("""
                        UPDATE messages SET status = 'error', updated_at = now()
                        WHERE status = 'generating'
                          AND updated_at < now() - make_interval(secs => ?)""")
                .param((double) staleAfter.toSeconds()).update();
    }

    public boolean setTitle(UUID conversation, String title) {
        return jdbc.sql("UPDATE conversations SET title = ? WHERE id = ? AND title IS NULL")
                .params(title, conversation).update() == 1;
    }

    /** Escritura condicional: solo gana quien partió del resumen que sigue vigente. */
    public boolean saveSummary(UUID conversation, String summary, long expectedUpto, long newUpto) {
        return jdbc.sql("""
                        UPDATE conversations SET summary = ?, summary_upto = ?
                        WHERE id = ? AND summary_upto = ?""")
                .params(summary, newUpto, conversation, expectedUpto).update() == 1;
    }
}
