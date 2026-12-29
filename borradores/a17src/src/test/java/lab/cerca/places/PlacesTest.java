package lab.cerca.places;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import lab.cerca.IntegrationTest;
import lab.cerca.geo.GeoPoint;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.transaction.support.TransactionTemplate;

class PlacesTest extends IntegrationTest {

    private static final GeoPoint HERE = new GeoPoint(4.6500, -74.0600);

    @Autowired private PlaceRepository places;
    @Autowired private TransactionTemplate tx;

    private void place(String name, double lat, double lon) {
        jdbc.sql("""
                INSERT INTO places (name, category, pos)
                VALUES (?, 'tienda', ST_SetSRID(ST_MakePoint(?, ?), 4326)::geography)
                """).params(name, lon, lat).update();
    }

    @Test
    void nearestComeOrderedByDistance() {
        place("lejos", 4.6600, -74.0600);
        place("cerca", 4.6505, -74.0600);
        place("media", 4.6530, -74.0600);

        assertThat(places.nearest(HERE, 2)).extracting(NearbyPlace::name).containsExactly("cerca", "media");
    }

    @Test
    void radiusIsInMeters() {
        // Un grado de latitud son unos 111 km: 0.001 es unos 111 m y 0.01, unos 1 106 m.
        place("a 111 m", 4.6510, -74.0600);
        place("a 1106 m", 4.6600, -74.0600);

        assertThat(places.within(HERE, 500, 10)).extracting(NearbyPlace::name).containsExactly("a 111 m");
    }

    @Test
    void zoneCoversThePoint() {
        assertThat(places.zonesAt(HERE)).extracting(Zone::name).containsExactly("Chapinero");
        assertThat(places.zonesAt(new GeoPoint(4.80, -74.20))).isEmpty();
    }

    @Test
    void swappedCoordinatesAreRejectedByTheApi() throws Exception {
        // lat=-74 y lon=4.65 son coordenadas válidas del planeta: solo la zona de servicio las para.
        mvc.perform(get("/api/places/nearest").param("lat", "-74.06").param("lon", "4.65"))
                .andExpect(status().isUnprocessableContent());
    }

    @Test
    void swappedCoordinatesAreRejectedByTheDatabase() {
        assertThatThrownBy(() -> place("al revés", -74.06, 4.65))
                .isInstanceOf(DataIntegrityViolationException.class);
    }

    @Test
    void nearestCanUseTheGistIndex() {
        place("uno", 4.6500, -74.0600);
        // Con pocas filas el planner prefiere leer todo: aquí se le prohíbe para ver si el índice sirve.
        String plan = tx.execute(status -> {
            jdbc.sql("SET LOCAL enable_seqscan = off").update();
            return String.join("\n", jdbc.sql("EXPLAIN " + PlaceRepository.NEAREST)
                    .param("lon", HERE.lon()).param("lat", HERE.lat()).param("k", 5)
                    .query(String.class).list());
        });

        assertThat(plan).contains("places_pos_gist");
    }
}
