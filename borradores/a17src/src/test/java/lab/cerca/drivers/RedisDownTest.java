package lab.cerca.drivers;

import static org.assertj.core.api.Assertions.assertThat;

import lab.cerca.IntegrationTest;
import lab.cerca.geo.GeoPoint;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.testcontainers.containers.GenericContainer;

class RedisDownTest extends IntegrationTest {

    @Autowired private DriverService drivers;
    @Autowired private GenericContainer<?> redis;

    @Test
    void withoutRedisTheAnswerComesFromPostgres() {
        var here = new GeoPoint(4.6500, -74.0600);
        var docker = redis.getDockerClient();
        docker.pauseContainerCmd(redis.getContainerId()).exec();
        try {
            Accepted accepted = drivers.report(7, here);
            assertThat(accepted.live()).isFalse();
            assertThat(accepted.history()).isTrue();
            writer.flushNow();

            Nearby nearby = drivers.nearby(here, 500, 10);
            assertThat(nearby.source()).isEqualTo("postgres");
            assertThat(nearby.drivers()).extracting(NearbyDriver::driverId).containsExactly(7);
        } finally {
            docker.unpauseContainerCmd(redis.getContainerId()).exec();
        }
    }
}
