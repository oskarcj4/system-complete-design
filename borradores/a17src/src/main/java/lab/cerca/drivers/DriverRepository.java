package lab.cerca.drivers;

import java.time.Clock;
import java.time.ZoneOffset;
import java.util.List;

import lab.cerca.AppProps;
import lab.cerca.geo.GeoPoint;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Repository;

@Repository
public class DriverRepository {

    private static final String POINT = "ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography";

    // El respaldo: la última posición guardada. Puede ir un lote atrasada.
    private static final String NEARBY = """
            SELECT driver_id AS "driverId", ST_Distance(pos, %1$s) AS meters
            FROM driver_last
            WHERE ST_DWithin(pos, %1$s, :radius) AND recorded_at >= :cutoff
            ORDER BY pos <-> %1$s
            LIMIT :limit
            """.formatted(POINT);

    private static final String TRACK = """
            SELECT ST_Y(pos::geometry) AS lat, ST_X(pos::geometry) AS lon, recorded_at AS "recordedAt"
            FROM driver_history
            WHERE driver_id = :id
            ORDER BY recorded_at DESC
            LIMIT :limit
            """;

    private final JdbcClient jdbc;
    private final AppProps.Drivers props;
    private final Clock clock;

    DriverRepository(JdbcClient jdbc, AppProps props, Clock clock) {
        this.jdbc = jdbc;
        this.props = props.drivers();
        this.clock = clock;
    }

    public List<NearbyDriver> nearby(GeoPoint at, int radiusMeters, int limit) {
        var cutoff = clock.instant().minus(props.ttl()).atOffset(ZoneOffset.UTC);
        return jdbc.sql(NEARBY)
                .param("lon", at.lon()).param("lat", at.lat())
                .param("radius", radiusMeters).param("limit", limit).param("cutoff", cutoff)
                .query(NearbyDriver.class).list();
    }

    public List<TrackPoint> track(int driverId, int limit) {
        return jdbc.sql(TRACK)
                .param("id", driverId).param("limit", limit)
                .query(TrackPoint.class).list();
    }
}
