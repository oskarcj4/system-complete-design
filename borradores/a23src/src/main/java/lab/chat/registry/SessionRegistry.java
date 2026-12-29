package lab.chat.registry;

import java.time.Instant;
import java.util.List;
import java.util.Optional;

import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.data.redis.core.script.DefaultRedisScript;
import org.springframework.data.redis.core.script.RedisScript;
import org.springframework.stereotype.Component;

import lab.chat.AppProps;

/**
 * En qué pod está cada persona: sess:{usuario} = "epoch|pod", con TTL.
 * El epoch crece con cada conexión; con él una conexión vieja no puede pisar ni borrar a una nueva.
 */
@Component
public class SessionRegistry {

    public record Entry(long epoch, String pod) {
        static Entry parse(String value) {
            int bar = value.indexOf('|');
            return new Entry(Long.parseLong(value.substring(0, bar)), value.substring(bar + 1));
        }

        String format() {
            return epoch + "|" + pod;
        }
    }

    // Escribe solo si no hay una conexión más nueva. Devuelve la entrada anterior, o "".
    private static final RedisScript<String> REGISTER = new DefaultRedisScript<>("""
            local old = redis.call('GET', KEYS[1])
            if old and tonumber(string.match(old, '^%d+')) > tonumber(ARGV[2]) then return 'STALE' end
            redis.call('SET', KEYS[1], ARGV[1], 'EX', ARGV[3])
            return old or ''""", String.class);

    // Renueva si sigue siendo mía; si no existe (Redis se reinició), la vuelve a crear.
    private static final RedisScript<Long> REFRESH = new DefaultRedisScript<>("""
            local old = redis.call('GET', KEYS[1])
            if not old or old == ARGV[1] then
              redis.call('SET', KEYS[1], ARGV[1], 'EX', ARGV[2])
              return 1
            end
            return 0""", Long.class);

    private static final RedisScript<Long> DELETE_IF_MINE = new DefaultRedisScript<>("""
            if redis.call('GET', KEYS[1]) == ARGV[1] then return redis.call('DEL', KEYS[1]) end
            return 0""", Long.class);

    private final StringRedisTemplate redis;
    private final AppProps props;

    public SessionRegistry(StringRedisTemplate redis, AppProps props) {
        this.redis = redis;
        this.props = props;
    }

    public long nextEpoch(String user) {
        return redis.opsForValue().increment("epoch:" + user);
    }

    /** Anota que user está en este pod. Devuelve la entrada que reemplazó, si había una. */
    public Optional<Entry> register(String user, long epoch) {
        String old = redis.execute(REGISTER, List.of(key(user)), new Entry(epoch, props.pod()).format(),
                Long.toString(epoch), ttlSeconds());
        return old == null || old.isEmpty() || old.equals("STALE") ? Optional.empty() : Optional.of(Entry.parse(old));
    }

    public void refresh(String user, long epoch) {
        redis.execute(REFRESH, List.of(key(user)), new Entry(epoch, props.pod()).format(), ttlSeconds());
        seen(user);
    }

    /** Compare-and-delete: solo borra si la entrada sigue siendo exactamente la que se vio. */
    public boolean remove(String user, Entry entry) {
        return redis.execute(DELETE_IF_MINE, List.of(key(user)), entry.format()) == 1;
    }

    public Optional<Entry> lookup(String user) {
        return Optional.ofNullable(redis.opsForValue().get(key(user))).map(Entry::parse);
    }

    public void seen(String user) {
        redis.opsForValue().set("seen:" + user, Long.toString(Instant.now().toEpochMilli()));
    }

    public Optional<Instant> lastSeen(String user) {
        return Optional.ofNullable(redis.opsForValue().get("seen:" + user))
                .map(v -> Instant.ofEpochMilli(Long.parseLong(v)));
    }

    private static String key(String user) {
        return "sess:" + user;
    }

    private String ttlSeconds() {
        return Long.toString(props.sessionTtl().toSeconds());
    }
}
