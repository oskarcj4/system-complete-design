package lab.pedidos.courier;

import java.time.Clock;
import java.util.List;
import java.util.Optional;
import java.util.Set;

import org.springframework.data.geo.Distance;
import org.springframework.data.geo.Metrics;
import org.springframework.data.geo.Point;
import org.springframework.data.redis.connection.RedisGeoCommands.GeoSearchCommandArgs;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.data.redis.domain.geo.GeoReference;
import org.springframework.stereotype.Component;

import lab.pedidos.AppProps;

/**
 * Dónde está cada repartidor. Un conjunto geoespacial para buscar por distancia y un conjunto ordenado con
 * la hora de la última señal, porque un miembro de GEO no vence solo. Recuerda: primero longitud.
 */
@Component
public class Positions {

    static final String GEO = "couriers:pos";
    static final String SEEN = "couriers:seen";

    private final StringRedisTemplate redis;
    private final AppProps props;
    private final Clock clock;

    public Positions(StringRedisTemplate redis, AppProps props, Clock clock) {
        this.redis = redis;
        this.props = props;
        this.clock = clock;
    }

    public void update(String courier, double lat, double lon) {
        redis.opsForGeo().add(GEO, new Point(lon, lat), courier);
        redis.opsForZSet().add(SEEN, courier, clock.millis());
    }

    public Optional<Point> of(String courier) {
        List<Point> points = redis.opsForGeo().position(GEO, courier);
        return points == null || points.isEmpty() ? Optional.empty() : Optional.ofNullable(points.getFirst());
    }

    /** Los que dieron señal hace poco, del más cercano al local al más lejano. */
    public List<String> nearest() {
        forgetStale();
        var d = props.dispatch();
        var found = redis.opsForGeo().search(GEO,
                GeoReference.fromCoordinate(d.restaurantLon(), d.restaurantLat()),
                new Distance(d.radiusKm(), Metrics.KILOMETERS),
                GeoSearchCommandArgs.newGeoSearchArgs().sortAscending().limit(d.candidates()));
        if (found == null) {
            return List.of();
        }
        return found.getContent().stream().map(r -> r.getContent().getName()).toList();
    }

    private void forgetStale() {
        long cutoff = clock.millis() - props.dispatch().staleAfter().toMillis();
        Set<String> gone = redis.opsForZSet().rangeByScore(SEEN, 0, cutoff);
        if (gone != null && !gone.isEmpty()) {
            Object[] members = gone.toArray();
            redis.opsForZSet().remove(SEEN, members);
            redis.opsForGeo().remove(GEO, gone.toArray(String[]::new));
        }
    }
}
