package lab.pedidos.notify;

import java.util.List;

import org.springframework.context.annotation.Profile;
import org.springframework.dao.DataAccessException;
import org.springframework.data.redis.connection.stream.Consumer;
import org.springframework.data.redis.connection.stream.MapRecord;
import org.springframework.data.redis.connection.stream.ReadOffset;
import org.springframework.data.redis.connection.stream.StreamOffset;
import org.springframework.data.redis.connection.stream.StreamReadOptions;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

import lab.pedidos.AppProps;

/**
 * Lee el stream con un grupo de consumo y deja el aviso en la bandeja del cliente. Entrega al menos una vez
 * más un efecto que no se repite (event_id es clave primaria): el cliente ve cada aviso una sola vez.
 */
@Component
@Profile("worker")
public class NotificationConsumer {

    static final String GROUP = "avisos";
    /** Un nombre fijo: al reiniciar, el worker recupera lo que había leído y no confirmó. */
    static final String CONSUMER = "worker";

    private final StringRedisTemplate redis;
    private final JdbcClient jdbc;
    private final AppProps props;

    public NotificationConsumer(StringRedisTemplate redis, JdbcClient jdbc, AppProps props) {
        this.redis = redis;
        this.jdbc = jdbc;
        this.props = props;
    }

    @Scheduled(fixedDelay = 500)
    void scheduled() {
        if (props.background()) {
            poll();
        }
    }

    public void poll() {
        ensureGroup();
        // Primero lo pendiente propio (offset 0) y después lo nuevo (">").
        drain(ReadOffset.from("0"));
        drain(ReadOffset.lastConsumed());
    }

    @SuppressWarnings("unchecked")
    private void drain(ReadOffset offset) {
        List<MapRecord<String, Object, Object>> records = redis.opsForStream().read(
                Consumer.from(GROUP, CONSUMER), StreamReadOptions.empty().count(100),
                StreamOffset.create(OutboxRelay.STREAM, offset));
        if (records == null) {
            return;
        }
        for (var record : records) {
            var v = record.getValue();
            record(Long.parseLong((String) v.get("id")), Long.parseLong((String) v.get("order")),
                    (String) v.get("type"));
            // Primero el efecto, después el ack: morir en medio repite el mensaje, no lo pierde.
            redis.opsForStream().acknowledge(OutboxRelay.STREAM, GROUP, record.getId());
            redis.opsForStream().delete(OutboxRelay.STREAM, record.getId());
        }
    }

    public void record(long eventId, long orderId, String type) {
        String text = switch (type) {
            case "order.paid" -> "Recibimos tu pago";
            case "order.assigned" -> "Un repartidor va por tu pedido";
            case "order.picked_up" -> "Tu pedido va en camino";
            case "order.delivered" -> "Pedido entregado";
            default -> "Tu pedido cambió";
        };
        jdbc.sql("""
                INSERT INTO notifications (event_id, order_id, customer_id, message)
                SELECT :event, id, customer_id, :text FROM orders WHERE id = :order
                ON CONFLICT (event_id) DO NOTHING
                """).param("event", eventId).param("text", text).param("order", orderId).update();
    }

    private void ensureGroup() {
        try {
            redis.opsForStream().createGroup(OutboxRelay.STREAM, ReadOffset.from("0"), GROUP);
        } catch (DataAccessException e) {
            // BUSYGROUP: ya existe. Si Redis está caído, lo dirá la lectura.
        }
    }
}
