package lab.cerca.drivers;

import java.time.Clock;
import java.util.ArrayList;
import java.util.List;

import lab.cerca.AppProps;
import lab.cerca.geo.GeoPoint;
import org.springframework.core.io.ClassPathResource;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.data.redis.core.script.DefaultRedisScript;
import org.springframework.data.redis.core.script.RedisScript;
import org.springframework.stereotype.Component;

/**
 * Las posiciones de ahora, en Redis. Dos conjuntos ordenados con los mismos miembros:
 * drivers:geo (el geohash como score) y drivers:seen (la hora del último reporte).
 */
@Component
public class LiveDrivers {

    static final String GEO = "drivers:geo";
    static final String SEEN = "drivers:seen";
    private static final int SWEEP_BATCH = 500;

    private static final RedisScript<Long> REPORT = script("redis/report.lua", Long.class);
    @SuppressWarnings("rawtypes")
    private static final RedisScript<List> NEARBY = script("redis/nearby.lua", List.class);
    private static final RedisScript<Long> SWEEP = script("redis/sweep.lua", Long.class);

    private final StringRedisTemplate redis;
    private final AppProps.Drivers props;
    private final Clock clock;

    LiveDrivers(StringRedisTemplate redis, AppProps props, Clock clock) {
        this.redis = redis;
        this.props = props.drivers();
        this.clock = clock;
    }

    public void report(int driverId, GeoPoint at) {
        redis.execute(REPORT, List.of(GEO, SEEN),
                String.valueOf(at.lon()), String.valueOf(at.lat()),
                String.valueOf(driverId), String.valueOf(clock.millis()));
    }

    public void remove(int driverId) {
        redis.opsForZSet().remove(GEO, String.valueOf(driverId));
        redis.opsForZSet().remove(SEEN, String.valueOf(driverId));
    }

    @SuppressWarnings("unchecked")
    public List<NearbyDriver> nearby(GeoPoint at, int radiusMeters, int limit) {
        List<String> flat = redis.execute(NEARBY, List.of(GEO, SEEN),
                String.valueOf(at.lon()), String.valueOf(at.lat()),
                String.valueOf(radiusMeters), String.valueOf(limit), String.valueOf(cutoffMillis()));
        List<NearbyDriver> out = new ArrayList<>(flat.size() / 2);
        for (int i = 0; i < flat.size(); i += 2) {
            out.add(new NearbyDriver(Integer.parseInt(flat.get(i)), Double.parseDouble(flat.get(i + 1))));
        }
        return out;
    }

    /** Saca hasta 500 repartidores callados. Devuelve cuántos sacó. */
    public long sweep() {
        if (!props.ghostFilter()) {
            return 0;
        }
        return redis.execute(SWEEP, List.of(GEO, SEEN),
                String.valueOf(cutoffMillis()), String.valueOf(SWEEP_BATCH));
    }

    private long cutoffMillis() {
        return props.ghostFilter() ? clock.millis() - props.ttl().toMillis() : 0;
    }

    private static <T> RedisScript<T> script(String path, Class<T> type) {
        DefaultRedisScript<T> s = new DefaultRedisScript<>();
        s.setLocation(new ClassPathResource(path));
        s.setResultType(type);
        return s;
    }
}
