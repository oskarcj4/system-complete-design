package lab.pedidos.pay;

import java.time.Clock;
import java.time.ZoneOffset;
import java.util.List;
import java.util.UUID;

import org.springframework.context.annotation.Profile;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

import lab.pedidos.AppProps;

/** Pregunta al proveedor por los pagos que quedaron en PENDING: el cliente pudo no volver nunca. */
@Component
@Profile("worker")
public class PaymentReconciler {

    private final JdbcClient jdbc;
    private final PaymentProvider provider;
    private final PaymentService payments;
    private final AppProps props;
    private final Clock clock;

    public PaymentReconciler(JdbcClient jdbc, PaymentProvider provider, PaymentService payments, AppProps props,
                             Clock clock) {
        this.jdbc = jdbc;
        this.provider = provider;
        this.payments = payments;
        this.props = props;
        this.clock = clock;
    }

    @Scheduled(fixedDelay = 5000)
    void scheduled() {
        if (props.background()) {
            run();
        }
    }

    public void run() {
        var cutoff = clock.instant().minus(props.payments().reconcileAfter()).atOffset(ZoneOffset.UTC);
        List<UUID> pending = jdbc.sql("""
                        SELECT id FROM payments WHERE status = 'PENDING' AND created_at < :cutoff LIMIT 100
                        """).param("cutoff", cutoff).query(UUID.class).list();
        for (UUID id : pending) {
            // Si el proveedor no lo conoce no se decide nada: la petición podría estar todavía en camino.
            provider.lookup(id.toString()).ifPresent(approved -> payments.settle(id, approved));
        }
    }
}
