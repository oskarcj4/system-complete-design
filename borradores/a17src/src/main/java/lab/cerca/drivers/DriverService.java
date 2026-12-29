package lab.cerca.drivers;

import java.time.Clock;
import java.time.temporal.ChronoUnit;

import lab.cerca.geo.GeoPoint;
import lab.cerca.history.Position;
import lab.cerca.history.PositionWriter;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.dao.DataAccessException;
import org.springframework.stereotype.Service;

@Service
public class DriverService {

    private static final Logger log = LoggerFactory.getLogger(DriverService.class);

    private final LiveDrivers live;
    private final DriverRepository repository;
    private final PositionWriter history;
    private final Clock clock;

    DriverService(LiveDrivers live, DriverRepository repository, PositionWriter history, Clock clock) {
        this.live = live;
        this.repository = repository;
        this.history = history;
        this.clock = clock;
    }

    public Accepted report(int driverId, GeoPoint at) {
        boolean inRedis = true;
        try {
            live.report(driverId, at);
        } catch (DataAccessException e) {
            inRedis = false;
            log.warn("posición sin Redis: {}", e.getMessage());
        }
        // PostgreSQL guarda microsegundos: se recorta aquí para que un reintento sea la misma fila.
        var now = clock.instant().truncatedTo(ChronoUnit.MICROS);
        boolean inHistory = history.offer(new Position(driverId, at, now));
        return new Accepted(driverId, inRedis, inHistory);
    }

    public Nearby nearby(GeoPoint at, int radiusMeters, int limit) {
        try {
            return new Nearby("redis", live.nearby(at, radiusMeters, limit));
        } catch (DataAccessException e) {
            log.warn("cercanos desde PostgreSQL: {}", e.getMessage());
            return new Nearby("postgres", repository.nearby(at, radiusMeters, limit));
        }
    }
}
