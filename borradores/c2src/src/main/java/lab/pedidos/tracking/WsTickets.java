package lab.pedidos.tracking;

import java.security.SecureRandom;
import java.time.Duration;
import java.util.HexFormat;
import java.util.Optional;

import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.stereotype.Component;

/**
 * El navegador no deja poner cabeceras en un WebSocket. En su lugar se pide, ya autenticado, un ticket
 * que dura 30 s y sirve una vez. Vive en Redis: lo puede canjear cualquiera de las dos réplicas.
 */
@Component
public class WsTickets {

    private final StringRedisTemplate redis;
    private final SecureRandom random = new SecureRandom();

    public WsTickets(StringRedisTemplate redis) {
        this.redis = redis;
    }

    public String issue(long orderId) {
        byte[] bytes = new byte[32];
        random.nextBytes(bytes);
        String ticket = HexFormat.of().formatHex(bytes);
        redis.opsForValue().set("ws:ticket:" + ticket, Long.toString(orderId), Duration.ofSeconds(30));
        return ticket;
    }

    public Optional<Long> redeem(String ticket) {
        // GETDEL: leer y borrar en un solo comando, así dos conexiones no canjean el mismo.
        return Optional.ofNullable(redis.opsForValue().getAndDelete("ws:ticket:" + ticket)).map(Long::parseLong);
    }
}
