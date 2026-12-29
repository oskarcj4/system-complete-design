package lab.docs.session;

import java.util.List;
import java.util.UUID;

import lab.docs.DocsProps;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.data.redis.core.script.DefaultRedisScript;
import org.springframework.stereotype.Component;

/**
 * Quién atiende cada documento: una clave con vencimiento. El lease solo reparte el trabajo;
 * lo que impide que dos procesos escriban es la época en PostgreSQL.
 */
@Component
public class Leases {

    private static final DefaultRedisScript<Long> RENEW = new DefaultRedisScript<>(
            "if redis.call('GET', KEYS[1]) == ARGV[1] then return redis.call('PEXPIRE', KEYS[1], ARGV[2]) end return 0",
            Long.class);
    private static final DefaultRedisScript<Long> RELEASE = new DefaultRedisScript<>(
            "if redis.call('GET', KEYS[1]) == ARGV[1] then return redis.call('DEL', KEYS[1]) end return 0",
            Long.class);

    private final StringRedisTemplate redis;
    private final DocsProps props;

    public Leases(StringRedisTemplate redis, DocsProps props) {
        this.redis = redis;
        this.props = props;
    }

    public String ownerOf(UUID doc) {
        return redis.opsForValue().get(key(doc));
    }

    public boolean tryAcquire(UUID doc) {
        return Boolean.TRUE.equals(redis.opsForValue().setIfAbsent(key(doc), props.nodeId(), props.lease()));
    }

    /** false: venció o ahora es de otro. */
    public boolean renew(UUID doc) {
        Long ok = redis.execute(RENEW, List.of(key(doc)), props.nodeId(), Long.toString(props.lease().toMillis()));
        return ok != null && ok == 1;
    }

    public void release(UUID doc) {
        redis.execute(RELEASE, List.of(key(doc)), props.nodeId());
    }

    private static String key(UUID doc) {
        return "lease:" + doc;
    }
}
