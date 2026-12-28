package lab.twitter;

import java.time.Duration;

import org.springframework.boot.context.properties.ConfigurationProperties;

/** Todo lo de app.* en application.yaml, en un solo lugar y con tipos. */
@ConfigurationProperties("app")
public record AppProps(boolean background, boolean lab, String crashAt, int celebrityThreshold,
        Snowflake snowflake, Timeline timeline, Fanout fanout, Counters counters) {

    public record Snowflake(Duration lease, long renewEveryMs, long maxBackwardsMs) {
    }

    public record Timeline(int maxEntries, Duration ttl) {
    }

    public record Fanout(String stream, String group, int pageSize, int parallelism, Duration block,
            Duration claimIdle) {
    }

    public record Counters(long flushEveryMs, long reconcileEveryMs, Duration quiet) {
    }
}
