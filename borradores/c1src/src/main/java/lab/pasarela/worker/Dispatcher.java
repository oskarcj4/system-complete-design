package lab.pasarela.worker;

import java.io.IOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.time.Instant;
import java.util.List;
import java.util.UUID;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.context.annotation.Profile;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Component;

import lab.pasarela.PasarelaProps;
import lab.pasarela.signing.WebhookSignature;

/** Manda los avisos pendientes de la outbox, firmados, y reintenta con espera creciente. */
@Component
@Profile("worker")
public class Dispatcher {

    private record Delivery(UUID id, String url, String secret, String payload, int attempts) {
    }

    private static final Logger log = LoggerFactory.getLogger(Dispatcher.class);

    private final JdbcClient jdbc;
    private final PasarelaProps props;
    private final HttpClient http = HttpClient.newBuilder()
            .connectTimeout(Duration.ofSeconds(2))
            .followRedirects(HttpClient.Redirect.NEVER)
            .build();

    public Dispatcher(JdbcClient jdbc, PasarelaProps props) {
        this.jdbc = jdbc;
        this.props = props;
    }

    public void runOnce() {
        // Reclamar: en un solo UPDATE se toman hasta 5 avisos y se apartan 30 s. SKIP LOCKED deja que otro
        // worker tome otros. Si este muere, a los 30 s vuelven a estar disponibles.
        List<Delivery> due = jdbc.sql("""
                UPDATE webhook_deliveries d
                SET attempts = d.attempts + 1, next_attempt_at = now() + interval '30 seconds'
                FROM merchants m
                WHERE m.id = d.merchant_id AND d.id IN (
                    SELECT id FROM webhook_deliveries
                    WHERE delivered_at IS NULL AND failed_at IS NULL AND next_attempt_at <= now()
                    ORDER BY next_attempt_at LIMIT 5 FOR UPDATE SKIP LOCKED)
                RETURNING d.id, m.webhook_url, m.webhook_secret, d.payload, d.attempts""")
                .query((rs, n) -> new Delivery(rs.getObject(1, UUID.class), rs.getString(2), rs.getString(3),
                        rs.getString(4), rs.getInt(5)))
                .list();
        due.forEach(this::send);
    }

    private void send(Delivery d) {
        String error;
        try {
            long now = Instant.now().getEpochSecond();
            HttpRequest request = HttpRequest.newBuilder(URI.create(d.url()))
                    .timeout(Duration.ofSeconds(5))
                    .header("Content-Type", "application/json")
                    .header("Pasarela-Signature", WebhookSignature.header(d.secret(), now, d.payload()))
                    .POST(HttpRequest.BodyPublishers.ofString(d.payload()))
                    .build();
            int status = http.send(request, HttpResponse.BodyHandlers.discarding()).statusCode();
            if (status >= 200 && status < 300) {
                jdbc.sql("UPDATE webhook_deliveries SET delivered_at = now(), last_error = NULL WHERE id = :id")
                        .param("id", d.id()).update();
                return;
            }
            error = "HTTP " + status;
        } catch (IOException e) {
            error = e.getClass().getSimpleName();
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            return;
        }
        boolean giveUp = d.attempts() >= props.dispatcher().maxAttempts();
        log.warn("Aviso {} intento {}: {}{}", d.id(), d.attempts(), error, giveUp ? " (abandonado)" : "");
        jdbc.sql("""
                UPDATE webhook_deliveries
                SET next_attempt_at = now() + make_interval(secs => :delay), last_error = :error,
                    failed_at = CASE WHEN :giveUp THEN now() END
                WHERE id = :id""")
                .param("delay", (double) backoff(props.dispatcher().firstDelay(), d.attempts()).toSeconds())
                .param("error", error).param("giveUp", giveUp).param("id", d.id()).update();
    }

    /** 10 s, 20 s, 40 s… con tope de 1 h. */
    static Duration backoff(Duration first, int attempts) {
        Duration delay = first.multipliedBy(1L << Math.min(attempts - 1, 20));
        return delay.compareTo(Duration.ofHours(1)) > 0 ? Duration.ofHours(1) : delay;
    }
}
