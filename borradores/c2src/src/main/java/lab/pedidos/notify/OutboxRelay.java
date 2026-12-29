package lab.pedidos.notify;

import java.util.List;
import java.util.Map;

import org.springframework.context.annotation.Profile;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;
import org.springframework.transaction.support.TransactionTemplate;

import lab.pedidos.AppProps;

/** Pasa los eventos de la tabla outbox al stream de Redis. Puede publicar uno dos veces; nunca se salta uno. */
@Component
@Profile("worker")
public class OutboxRelay {

    public static final String STREAM = "events";

    private final JdbcClient jdbc;
    private final TransactionTemplate tx;
    private final StringRedisTemplate redis;
    private final AppProps props;

    public OutboxRelay(JdbcClient jdbc, TransactionTemplate tx, StringRedisTemplate redis, AppProps props) {
        this.jdbc = jdbc;
        this.tx = tx;
        this.redis = redis;
        this.props = props;
    }

    record Event(long id, long orderId, String type) {
    }

    @Scheduled(fixedDelay = 500)
    void scheduled() {
        if (props.background()) {
            publishPending();
        }
    }

    public int publishPending() {
        return tx.execute(s -> {
            List<Event> events = jdbc.sql("""
                    SELECT id, order_id, type FROM outbox WHERE published_at IS NULL
                    ORDER BY id LIMIT 100 FOR UPDATE SKIP LOCKED
                    """).query(Event.class).list();
            for (Event e : events) {
                // Si el proceso muere después del XADD y antes del commit, el evento sale otra vez.
                redis.opsForStream().add(STREAM, Map.of("id", Long.toString(e.id()),
                        "order", Long.toString(e.orderId()), "type", e.type()));
                jdbc.sql("UPDATE outbox SET published_at = now() WHERE id = :id").param("id", e.id()).update();
            }
            return events.size();
        });
    }
}
