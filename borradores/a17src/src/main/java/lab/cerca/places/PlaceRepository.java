package lab.cerca.places;

import java.util.List;

import lab.cerca.geo.GeoPoint;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Repository;

@Repository
public class PlaceRepository {

    // El punto se arma dentro de la consulta: longitud primero. No lo saques a una CTE ni a una
    // subconsulta: con <->, el índice solo se usa si ese lado es una constante.
    private static final String POINT = "ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography";

    static final String NEAREST = """
            SELECT id, name, category, ST_Distance(pos, %1$s) AS meters
            FROM places
            ORDER BY pos <-> %1$s
            LIMIT :k
            """.formatted(POINT);

    static final String WITHIN = """
            SELECT id, name, category, ST_Distance(pos, %1$s) AS meters
            FROM places
            WHERE ST_DWithin(pos, %1$s, :radius)
            ORDER BY meters, id
            LIMIT :limit
            """.formatted(POINT);

    static final String ZONES_AT = """
            SELECT id, name
            FROM zones
            WHERE ST_Covers(area, %s)
            ORDER BY id
            """.formatted(POINT);

    private final JdbcClient jdbc;

    PlaceRepository(JdbcClient jdbc) {
        this.jdbc = jdbc;
    }

    public List<NearbyPlace> nearest(GeoPoint p, int k) {
        return jdbc.sql(NEAREST)
                .param("lon", p.lon()).param("lat", p.lat()).param("k", k)
                .query(NearbyPlace.class).list();
    }

    public List<NearbyPlace> within(GeoPoint p, double radius, int limit) {
        return jdbc.sql(WITHIN)
                .param("lon", p.lon()).param("lat", p.lat())
                .param("radius", radius).param("limit", limit)
                .query(NearbyPlace.class).list();
    }

    public List<Zone> zonesAt(GeoPoint p) {
        return jdbc.sql(ZONES_AT)
                .param("lon", p.lon()).param("lat", p.lat())
                .query(Zone.class).list();
    }
}
