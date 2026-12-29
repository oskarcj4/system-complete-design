package lab.cuotas;

import java.time.Duration;
import org.springframework.boot.context.properties.ConfigurationProperties;

@ConfigurationProperties("lab")
public record Props(
    int capacity,
    int refillPerSecond,
    int maxQueue,
    int maxTokens,
    Duration lease,
    Duration heartbeat,
    Duration queueWait,
    int routeThreshold,
    String smallModel,
    String mediumModel,
    int smallWeight,
    int mediumWeight,
    String ollamaUrl,
    Duration ollamaTimeout,
    String keepAlive,
    boolean workerEnabled) {
}
