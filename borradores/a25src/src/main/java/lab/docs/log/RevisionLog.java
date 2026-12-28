package lab.docs.log;

import java.sql.ResultSet;
import java.sql.SQLException;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

import lab.docs.DocsProps;
import lab.docs.ot.OpJson;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Repository;
import org.springframework.transaction.support.TransactionTemplate;
import tools.jackson.databind.json.JsonMapper;

@Repository
public class RevisionLog {

    public record Head(long epoch, long rev) {
    }

    private final JdbcClient db;
    private final TransactionTemplate tx;
    private final JsonMapper json;
    private final long pauseMillis;

    public RevisionLog(JdbcClient db, TransactionTemplate tx, JsonMapper json, DocsProps props) {
        this.db = db;
        this.tx = tx;
        this.json = json;
        this.pauseMillis = props.pauseBeforeAppend().toMillis();
    }

    /** Toma el documento: sube la época. Desde aquí, el dueño anterior ya no puede escribir. */
    public Optional<Head> claim(UUID doc) {
        return db.sql("UPDATE documents SET epoch = epoch + 1 WHERE id = ? RETURNING epoch, head_rev")
                .param(doc)
                .query((rs, i) -> new Head(rs.getLong("epoch"), rs.getLong("head_rev")))
                .optional();
    }

    /**
     * Escribe las revisiones, en orden, solo si la época sigue siendo la mía y el log está donde creo.
     * Devuelve false sin escribir nada si no: otro proceso tomó el documento.
     */
    public boolean append(UUID doc, long epoch, List<Revision> batch) {
        long first = batch.getFirst().rev();
        long last = batch.getLast().rev();
        labPause();
        return Boolean.TRUE.equals(tx.execute(status -> {
            // La fila queda bloqueada hasta el COMMIT: dos escritores del mismo documento van en fila.
            int owns = db.sql("UPDATE documents SET head_rev = ? WHERE id = ? AND epoch = ? AND head_rev = ?")
                    .params(last, doc, epoch, first - 1)
                    .update();
            if (owns == 0) {
                return false;
            }
            for (Revision r : batch) {
                db.sql("""
                        INSERT INTO revisions (doc_id, rev, op, client_id, seq, user_name, epoch)
                        VALUES (?, ?, CAST(? AS jsonb), ?, ?, ?, ?)""")
                        .params(doc, r.rev(), json.writeValueAsString(OpJson.write(r.op())),
                                r.clientId(), r.seq(), r.user(), epoch)
                        .update();
            }
            return true;
        }));
    }

    /** Laboratorio: imita una pausa larga del recolector entre decidir y escribir. */
    private void labPause() {
        if (pauseMillis > 0) {
            try {
                Thread.sleep(pauseMillis);
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
                throw new IllegalStateException(e);
            }
        }
    }

    public List<Revision> after(UUID doc, long rev) {
        return db.sql("SELECT rev, op, client_id, seq, user_name FROM revisions WHERE doc_id = ? AND rev > ? ORDER BY rev")
                .params(doc, rev)
                .query(this::row)
                .list();
    }

    /** Para reconocer un reenvío: la misma pestaña, el mismo número de envío. */
    public Optional<Revision> find(UUID doc, String clientId, long seq) {
        return db.sql("""
                SELECT rev, op, client_id, seq, user_name FROM revisions
                WHERE doc_id = ? AND client_id = ? AND seq = ?""")
                .params(doc, clientId, seq)
                .query(this::row)
                .optional();
    }

    private Revision row(ResultSet rs, int i) throws SQLException {
        return new Revision(rs.getLong("rev"), OpJson.read(json.readTree(rs.getString("op"))),
                rs.getString("client_id"), rs.getLong("seq"), rs.getString("user_name"));
    }
}
