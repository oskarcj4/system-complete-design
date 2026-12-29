package lab.twitter.timeline;

import java.time.Duration;
import java.util.ArrayList;
import java.util.List;

import org.springframework.data.domain.Range;
import org.springframework.data.redis.connection.Limit;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.data.redis.core.script.DefaultRedisScript;
import org.springframework.data.redis.core.script.RedisScript;
import org.springframework.stereotype.Component;

import lab.twitter.AppProps;

/**
 * Una timeline es un sorted set con todos los puntajes en 0: Redis la ordena por el texto del miembro.
 * El miembro es el id rellenado a 19 cifras, así que el orden del texto es el orden del número.
 * No se usa el id como puntaje: el puntaje es un double y pierde precisión por encima de 2^53.
 */
@Component
public class Timelines {

    /** El id 0. Hace que una timeline sin tweets exista, y queda fuera de toda lectura. */
    static final String SENTINEL = pad(0);

    /** Agrega a las timelines que ya existen y las recorta. KEYS: las timelines. ARGV: el máximo y los miembros. */
    private static final RedisScript<Long> PUSH = new DefaultRedisScript<>("""
            local max = tonumber(ARGV[1])
            local written = 0
            for _, key in ipairs(KEYS) do
              if redis.call('EXISTS', key) == 1 then
                for i = 2, #ARGV do
                  redis.call('ZADD', key, 0, ARGV[i])
                end
                redis.call('ZREMRANGEBYRANK', key, 0, -(max + 1))
                written = written + 1
              end
            end
            return written
            """, Long.class);

    private final StringRedisTemplate redis;
    private final int maxEntries;
    private final Duration ttl;

    public Timelines(StringRedisTemplate redis, AppProps props) {
        this.redis = redis;
        this.maxEntries = props.timeline().maxEntries();
        this.ttl = props.timeline().ttl();
    }

    static String pad(long id) {
        return String.format("%019d", id);
    }

    private static String key(long userId) {
        return "tl:" + userId;
    }

    private static String readyKey(long userId) {
        return "tlok:" + userId;
    }

    /** Repetirlo no duplica nada: agregar a un set un miembro que ya está no cambia el set. */
    public long push(List<Long> userIds, List<Long> tweetIds) {
        if (userIds.isEmpty() || tweetIds.isEmpty()) {
            return 0;
        }
        List<String> keys = userIds.stream().map(Timelines::key).toList();
        List<String> args = new ArrayList<>(tweetIds.size() + 1);
        args.add(Integer.toString(maxEntries));
        tweetIds.forEach(id -> args.add(pad(id)));
        Long written = redis.execute(PUSH, keys, args.toArray());
        return written == null ? 0 : written;
    }

    public void remove(long userId, List<Long> tweetIds) {
        if (!tweetIds.isEmpty()) {
            redis.opsForZSet().remove(key(userId), tweetIds.stream().map(Timelines::pad).toArray());
        }
    }

    /** true: está construida. Las dos claves, por si Redis desalojó solo una. */
    public boolean isReady(long userId) {
        return redis.countExistingKeys(List.of(key(userId), readyKey(userId))) == 2;
    }

    /** Desde este momento el fan-out escribe en ella, aunque todavía no esté completa. */
    public void open(long userId) {
        redis.opsForZSet().add(key(userId), SENTINEL, 0);
        redis.expire(key(userId), ttl);
    }

    public void markReady(long userId) {
        redis.opsForValue().set(readyKey(userId), "1", ttl);
    }

    /** Quien lee sigue activo: se renueva el plazo. El fan-out no lo renueva. */
    public void touch(long userId) {
        redis.expire(key(userId), ttl);
        redis.expire(readyKey(userId), ttl);
    }

    /** Hasta count ids menores que before, del más nuevo al más viejo. */
    public List<Long> read(long userId, long before, int count) {
        Range<String> range = Range.of(Range.Bound.exclusive(SENTINEL), Range.Bound.exclusive(pad(before)));
        return redis.opsForZSet().reverseRangeByLex(key(userId), range, Limit.limit().count(count)).stream()
                .map(Long::parseLong)
                .toList();
    }
}
