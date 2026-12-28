package lab.twitter.counters;

import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.UUID;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.data.redis.core.script.DefaultRedisScript;
import org.springframework.data.redis.core.script.RedisScript;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Component;
import org.springframework.transaction.support.TransactionTemplate;

import lab.twitter.AppProps;

/** Write-behind: aparta lo acumulado como un lote con nombre y lo suma en PostgreSQL una sola vez. */
@Component
public class CounterFlusher {

    static final String FLUSHING = "likes:flushing";
    private static final String BATCH = "batch";

    /** Si no hay un lote a medias, convierte lo pendiente en uno. Devuelve 1 si hay lote para aplicar. */
    private static final RedisScript<Long> CLAIM = new DefaultRedisScript<>("""
            if redis.call('EXISTS', KEYS[2]) == 0 then
              if redis.call('EXISTS', KEYS[1]) == 0 then return 0 end
              redis.call('RENAME', KEYS[1], KEYS[2])
              redis.call('HSET', KEYS[2], 'batch', ARGV[1])
            end
            return 1
            """, Long.class);

    /** Borra el lote solo si sigue siendo el que se aplicó. */
    private static final RedisScript<Long> DROP = new DefaultRedisScript<>("""
            if redis.call('HGET', KEYS[1], 'batch') == ARGV[1] then return redis.call('DEL', KEYS[1]) end
            return 0
            """, Long.class);

    private static final Logger log = LoggerFactory.getLogger(CounterFlusher.class);

    private final JdbcClient jdbc;
    private final TransactionTemplate tx;
    private final StringRedisTemplate redis;
    private final long quietMs;

    public CounterFlusher(JdbcClient jdbc, TransactionTemplate tx, StringRedisTemplate redis, AppProps props) {
        this.jdbc = jdbc;
        this.tx = tx;
        this.redis = redis;
        this.quietMs = props.counters().quiet().toMillis();
    }

    public int flushOnce() {
        Long ready = redis.execute(CLAIM, List.of(Likes.PENDING, FLUSHING), UUID.randomUUID().toString());
        if (ready == null || ready == 0) {
            return 0;
        }
        Map<Object, Object> entries = redis.opsForHash().entries(FLUSHING);
        Object batch = entries.remove(BATCH);
        if (batch == null) {
            return 0;
        }
        // En orden de id: dos volcados a la vez toman las filas en el mismo orden y no se abrazan.
        TreeMap<Long, Long> deltas = new TreeMap<>();
        entries.forEach((id, delta) -> deltas.put(Long.parseLong((String) id), Long.parseLong((String) delta)));
        apply(UUID.fromString((String) batch), deltas);
        redis.execute(DROP, List.of(FLUSHING), batch);
        return deltas.size();
    }

    /** El id del lote y las sumas, en la misma transacción. Un lote repetido no suma. */
    boolean apply(UUID batch, TreeMap<Long, Long> deltas) {
        Boolean applied = tx.execute(status -> {
            if (jdbc.sql("INSERT INTO counter_batches (batch_id) VALUES (?) ON CONFLICT DO NOTHING")
                    .param(batch).update() == 0) {
                return false;
            }
            deltas.forEach((tweetId, delta) -> jdbc.sql("""
                    INSERT INTO tweet_counts (tweet_id, likes) VALUES (?, ?)
                    ON CONFLICT (tweet_id) DO UPDATE SET likes = tweet_counts.likes + excluded.likes""")
                    .params(tweetId, delta).update());
            return true;
        });
        return Boolean.TRUE.equals(applied);
    }

    /**
     * Recuenta desde la tabla likes. Salta los tweets que todavía se mueven: con un like reciente o con una
     * suma sin volcar, el recuento sumaría dos veces.
     */
    public int reconcileOnce() {
        List<long[]> wrong = jdbc.sql("""
                SELECT t.id, count(l.user_id)
                FROM tweets t
                LEFT JOIN likes l ON l.tweet_id = t.id
                LEFT JOIN tweet_counts c ON c.tweet_id = t.id
                GROUP BY t.id, c.likes
                HAVING count(l.user_id) <> coalesce(c.likes, 0)
                   AND coalesce(max(l.created_at), 'epoch') < now() - make_interval(secs => ? / 1000.0)""")
                .param(quietMs)
                .query((rs, i) -> new long[] {rs.getLong(1), rs.getLong(2)})
                .list();
        int fixed = 0;
        for (long[] row : wrong) {
            String id = Long.toString(row[0]);
            if (redis.opsForHash().hasKey(Likes.PENDING, id) || redis.opsForHash().hasKey(FLUSHING, id)) {
                continue;
            }
            jdbc.sql("""
                    INSERT INTO tweet_counts (tweet_id, likes) VALUES (?, ?)
                    ON CONFLICT (tweet_id) DO UPDATE SET likes = excluded.likes""")
                    .params(row[0], row[1]).update();
            log.info("Corregí el contador del tweet {}: {}", id, row[1]);
            fixed++;
        }
        return fixed;
    }
}
