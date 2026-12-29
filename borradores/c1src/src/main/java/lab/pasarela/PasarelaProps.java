package lab.pasarela;

import java.time.Duration;

import org.springframework.boot.context.properties.ConfigurationProperties;

@ConfigurationProperties("pasarela")
public record PasarelaProps(boolean background, String replicaUrl, String adminToken, Chaos chaos,
                            Reconciliation reconciliation, Dispatcher dispatcher, Tienda tienda, Stripe stripe) {

    public record Chaos(boolean loseResponse) {
    }

    public record Reconciliation(int parallelism) {
    }

    public record Dispatcher(int maxAttempts, Duration firstDelay) {
    }

    public record Tienda(boolean fail) {
    }

    public record Stripe(String apiKey, String webhookSecret, long tolerance) {
    }
}
