package lab.cobros;

import java.time.Duration;

import org.springframework.boot.context.properties.ConfigurationProperties;

/** Los interruptores de los experimentos; todos salen de application.yaml. */
@ConfigurationProperties("cobros")
public record CobrosProps(int partitions, boolean dedupe, boolean orderGuard, String poison, long processMs,
                          String crashOn, boolean parallel, int concurrency,
                          Duration retryFirst, Duration retrySecond) {
}
