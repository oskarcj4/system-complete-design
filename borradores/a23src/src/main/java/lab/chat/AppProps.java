package lab.chat;

import java.time.Duration;

import org.springframework.boot.context.properties.ConfigurationProperties;

@ConfigurationProperties("app")
public record AppProps(String pod, boolean background, Duration sessionTtl, Duration redeliverAfter,
        int batchSize, int admissionPerSecond, Duration drainSpread) {
}
