package lab.pedidos.tracking;

import java.time.Clock;
import java.util.LinkedHashMap;
import java.util.Map;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.dao.DataAccessException;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.stereotype.Component;

import tools.jackson.databind.json.JsonMapper;

import lab.pedidos.order.Order;

/**
 * Publica por Pub/Sub lo que pasa con un pedido, en el canal order.{id}. Lo reciben todas las réplicas que
 * escuchan en ese momento y nadie más: es un aviso en vivo, no un registro. La verdad está en PostgreSQL.
 */
@Component
public class Publisher {

    private static final Logger log = LoggerFactory.getLogger(Publisher.class);
    static final String CHANNEL = "order.";

    private final StringRedisTemplate redis;
    private final JsonMapper json;
    private final Clock clock;

    public Publisher(StringRedisTemplate redis, JsonMapper json, Clock clock) {
        this.redis = redis;
        this.json = json;
        this.clock = clock;
    }

    public void status(Order order) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("type", "status");
        m.put("status", order.status());
        m.put("courier", order.courierId());
        m.put("version", order.version());
        send(order.id(), m);
    }

    public void position(long orderId, double lat, double lon) {
        send(orderId, Map.of("type", "position", "lat", lat, "lon", lon, "at", clock.millis()));
    }

    private void send(long orderId, Map<String, Object> message) {
        try {
            redis.convertAndSend(CHANNEL + orderId, json.writeValueAsString(message));
        } catch (DataAccessException redisDown) {
            // El cambio ya está guardado; el navegador lo verá al reconectarse.
            log.warn("No se pudo publicar el pedido {}", orderId);
        }
    }
}
