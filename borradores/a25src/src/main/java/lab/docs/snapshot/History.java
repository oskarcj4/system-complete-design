package lab.docs.snapshot;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

import lab.docs.DocsProps;
import lab.docs.log.Revision;
import lab.docs.log.RevisionLog;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Component;

/** El documento en una revisión: el último snapshot que sirva, más el log que vino después. */
@Component
public class History {

    public record State(long rev, String text) {
    }

    private record Snapshot(long rev, String key, String sha256) {
    }

    private static final Logger log = LoggerFactory.getLogger(History.class);

    private final JdbcClient db;
    private final RevisionLog revisions;
    private final SnapshotStore store;
    private final int every;

    public History(JdbcClient db, RevisionLog revisions, SnapshotStore store, DocsProps props) {
        this.db = db;
        this.revisions = revisions;
        this.store = store;
        this.every = props.snapshotEvery();
    }

    public State load(UUID doc) {
        State state = latestSnapshot(doc).orElse(new State(0, ""));
        for (Revision r : revisions.after(doc, state.rev())) {
            state = new State(r.rev(), r.op().apply(state.text()));
        }
        return state;
    }

    /** Del más nuevo al más viejo. Uno que falta o no coincide con su hash se salta: el log alcanza. */
    private Optional<State> latestSnapshot(UUID doc) {
        List<Snapshot> found = db.sql("SELECT rev, object_key, sha256 FROM snapshots WHERE doc_id = ? ORDER BY rev DESC")
                .param(doc)
                .query((rs, i) -> new Snapshot(rs.getLong("rev"), rs.getString("object_key"), rs.getString("sha256")))
                .list();
        for (Snapshot s : found) {
            try {
                Optional<byte[]> bytes = store.get(s.key());
                if (bytes.isPresent() && sha256(bytes.get()).equals(s.sha256())) {
                    return Optional.of(new State(s.rev(), new String(bytes.get(), StandardCharsets.UTF_8)));
                }
                log.warn("snapshot {} de {} inservible: {}", s.rev(), doc, bytes.isPresent() ? "hash distinto" : "no está");
            } catch (RuntimeException e) {
                log.warn("snapshot {} de {} no se pudo leer: {}", s.rev(), doc, e.toString());
            }
        }
        return Optional.empty();
    }

    public boolean due(long rev) {
        return rev > 0 && rev % every == 0;
    }

    /** Un snapshot es un atajo: si falla, se avisa y se sigue. */
    public void save(UUID doc, State state) {
        try {
            byte[] bytes = state.text().getBytes(StandardCharsets.UTF_8);
            String key = "docs/%s/snap/%012d.txt".formatted(doc, state.rev());
            store.put(key, bytes);
            db.sql("INSERT INTO snapshots (doc_id, rev, object_key, sha256) VALUES (?, ?, ?, ?) ON CONFLICT DO NOTHING")
                    .params(doc, state.rev(), key, sha256(bytes))
                    .update();
        } catch (RuntimeException e) {
            log.warn("no se guardó el snapshot {} de {}: {}", state.rev(), doc, e.toString());
        }
    }

    private static String sha256(byte[] bytes) {
        try {
            return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(bytes));
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);
        }
    }
}
