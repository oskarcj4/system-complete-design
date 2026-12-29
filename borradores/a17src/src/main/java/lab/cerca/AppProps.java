package lab.cerca;

import java.time.Duration;

import org.springframework.boot.context.properties.ConfigurationProperties;

@ConfigurationProperties("app")
public record AppProps(Area area, Drivers drivers, History history) {

    public record Area(boolean check, double minLat, double maxLat, double minLon, double maxLon) {}

    public record Drivers(Duration ttl, boolean ghostFilter, Duration sweepEvery) {}

    public record History(String writer, int threads, int capacity, int batchSize,
                          Duration flushEvery, boolean background) {}
}
