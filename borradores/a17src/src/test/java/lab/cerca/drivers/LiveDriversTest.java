package lab.cerca.drivers;

import static org.assertj.core.api.Assertions.assertThat;

import java.time.Duration;

import lab.cerca.IntegrationTest;
import lab.cerca.geo.GeoPoint;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

class LiveDriversTest extends IntegrationTest {

    private static final GeoPoint HERE = new GeoPoint(4.6500, -74.0600);

    @Autowired private LiveDrivers live;

    private static GeoPoint north(double degrees) {
        return new GeoPoint(HERE.lat() + degrees, HERE.lon());
    }

    @Test
    void nearbyComesOrderedByDistance() {
        live.report(1, north(0.004));
        live.report(2, north(0.001));

        assertThat(live.nearby(HERE, 1000, 10)).extracting(NearbyDriver::driverId).containsExactly(2, 1);
    }

    @Test
    void aSilentDriverDisappears() {
        live.report(1, north(0.001));
        clock.advance(Duration.ofSeconds(16));

        assertThat(live.nearby(HERE, 1000, 10)).isEmpty();
        // Sigue en el conjunto: GEO no vence por miembro. Solo se filtró.
        assertThat(redisTemplate.opsForZSet().size("drivers:geo")).isEqualTo(1);
    }

    @Test
    void theSweepRemovesFromBothSets() {
        live.report(1, north(0.001));
        clock.advance(Duration.ofSeconds(16));
        live.report(2, north(0.002));

        assertThat(live.sweep()).isEqualTo(1);
        assertThat(redisTemplate.opsForZSet().size("drivers:geo")).isEqualTo(1);
        assertThat(redisTemplate.opsForZSet().size("drivers:seen")).isEqualTo(1);
    }

    @Test
    void ghostsDoNotUseUpTheLimit() {
        live.report(1, north(0.001));
        live.report(2, north(0.002));
        clock.advance(Duration.ofSeconds(16));
        live.report(3, north(0.003));

        assertThat(live.nearby(HERE, 1000, 1)).extracting(NearbyDriver::driverId).containsExactly(3);
    }

    @Test
    void goingOfflineRemovesTheDriver() {
        live.report(1, north(0.001));
        live.remove(1);

        assertThat(live.nearby(HERE, 1000, 10)).isEmpty();
    }
}
