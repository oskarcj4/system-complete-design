package lab.pasarela.worker;

import java.util.List;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.context.annotation.Profile;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Component;

import lab.pasarela.payment.PaymentService;
import lab.pasarela.provider.Provider;
import lab.pasarela.provider.ProviderPayment;

/** Procesa la inbox. No le cree al evento: pregunta a Stripe cómo está ese cobro ahora. */
@Component
@Profile("worker")
public class ProviderEventWorker {

    private record Pending(String eventId, String intent) {
    }

    private static final Logger log = LoggerFactory.getLogger(ProviderEventWorker.class);

    private final JdbcClient jdbc;
    private final Provider provider;
    private final PaymentService payments;

    public ProviderEventWorker(JdbcClient jdbc, Provider provider, PaymentService payments) {
        this.jdbc = jdbc;
        this.provider = provider;
        this.payments = payments;
    }

    public void runOnce() {
        List<Pending> pending = jdbc.sql("""
                SELECT event_id, object_id FROM provider_events
                WHERE processed_at IS NULL AND attempts < 10 ORDER BY received_at LIMIT 20""")
                .query((rs, n) -> new Pending(rs.getString(1), rs.getString(2))).list();
        for (Pending event : pending) {
            try {
                ProviderPayment current = provider.retrieve(event.intent());
                if (current.paymentId() != null && exists(current)) {
                    payments.apply(current.paymentId(), current);       // aplicar dos veces no hace nada nuevo
                }
                jdbc.sql("UPDATE provider_events SET processed_at = now() WHERE event_id = :id")
                        .param("id", event.eventId()).update();
            } catch (RuntimeException e) {
                log.warn("Evento {}: {}", event.eventId(), e.getMessage());
                jdbc.sql("""
                        UPDATE provider_events SET attempts = attempts + 1, last_error = :error
                        WHERE event_id = :id""")
                        .param("error", String.valueOf(e.getMessage())).param("id", event.eventId()).update();
            }
        }
    }

    private boolean exists(ProviderPayment p) {
        return jdbc.sql("SELECT count(*) FROM payments WHERE id = :id")
                .param("id", p.paymentId()).query(Integer.class).single() == 1;
    }
}
