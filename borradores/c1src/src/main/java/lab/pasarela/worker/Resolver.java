package lab.pasarela.worker;

import java.util.List;
import java.util.UUID;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.context.annotation.Profile;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Component;

import lab.pasarela.payment.Payment;
import lab.pasarela.payment.PaymentService;
import lab.pasarela.payment.PaymentStore;

/**
 * Los pagos que quedaron abiertos se vuelven a pedir con LA MISMA clave: Stripe devuelve el resultado del primer
 * intento en lugar de cobrar otra vez. Stripe guarda las claves al menos 24 h; a las 23 se deja de insistir.
 */
@Component
@Profile("worker")
public class Resolver {

    private static final Logger log = LoggerFactory.getLogger(Resolver.class);

    private final JdbcClient jdbc;
    private final PaymentStore store;
    private final PaymentService payments;

    public Resolver(JdbcClient jdbc, PaymentStore store, PaymentService payments) {
        this.jdbc = jdbc;
        this.store = store;
        this.payments = payments;
    }

    public void runOnce() {
        // updated_at deja 60 s de margen: la request original todavía puede estar esperando a Stripe.
        List<UUID> open = jdbc.sql("""
                SELECT id FROM payments
                WHERE status IN ('pending', 'unknown')
                  AND updated_at < now() - interval '60 seconds'
                  AND created_at > now() - interval '23 hours'
                ORDER BY updated_at LIMIT 20""")
                .query(UUID.class).list();
        for (UUID id : open) {
            try {
                Payment p = store.get(id);
                if (p.status().open()) {
                    Payment after = payments.execute(p);
                    log.info("Pago {} resuelto: {}", id, after.status());
                }
            } catch (RuntimeException e) {
                log.warn("Pago {} sigue abierto: {}", id, e.getMessage());
            }
        }
    }
}
