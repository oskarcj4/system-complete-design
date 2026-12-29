package lab.twitter.fanout;

import java.util.List;
import java.util.Map;

import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Component;
import org.springframework.transaction.support.TransactionTemplate;

import lab.twitter.AppProps;

/** Pasa los pedidos de fan-out de la outbox al stream. */
@Component
public class OutboxRelay {

    private record Row(long tweetId, long authorId) {
    }

    private final JdbcClient jdbc;
    private final TransactionTemplate tx;
    private final StringRedisTemplate redis;
    private final String stream;

    public OutboxRelay(JdbcClient jdbc, TransactionTemplate tx, StringRedisTemplate redis, AppProps props) {
        this.jdbc = jdbc;
        this.tx = tx;
        this.redis = redis;
        this.stream = props.fanout().stream();
    }

    /**
     * Publica hasta 100 pedidos. SKIP LOCKED: dos relays se reparten las filas. Si muere después del XADD y
     * antes del commit, publica otra vez: repetir un fan-out no cambia nada.
     */
    public int relayOnce() {
        Integer sent = tx.execute(status -> {
            List<Row> rows = jdbc.sql("""
                    SELECT tweet_id, author_id FROM fanout_outbox
                    ORDER BY tweet_id LIMIT 100 FOR UPDATE SKIP LOCKED""")
                    .query((rs, i) -> new Row(rs.getLong(1), rs.getLong(2)))
                    .list();
            for (Row row : rows) {
                redis.opsForStream().add(stream, Map.of(
                        "tweetId", Long.toString(row.tweetId()),
                        "authorId", Long.toString(row.authorId())));
                jdbc.sql("DELETE FROM fanout_outbox WHERE tweet_id = ?").param(row.tweetId()).update();
            }
            return rows.size();
        });
        return sent == null ? 0 : sent;
    }
}
