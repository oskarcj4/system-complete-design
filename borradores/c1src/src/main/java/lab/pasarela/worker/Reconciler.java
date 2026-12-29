package lab.pasarela.worker;

import java.sql.Timestamp;
import java.time.Instant;
import java.time.LocalDate;
import java.time.ZoneOffset;
import java.time.temporal.ChronoUnit;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.context.annotation.Profile;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Component;

import lab.pasarela.payment.Payment;
import lab.pasarela.payment.PaymentService;
import lab.pasarela.payment.PaymentStatus;
import lab.pasarela.payment.PaymentStore;
import lab.pasarela.provider.Provider;
import lab.pasarela.provider.ProviderPayment;
import lab.pasarela.provider.ProviderPayment.Outcome;

/**
 * La conciliación de un día: dos columnas, lo nuestro y lo de Stripe, y cada diferencia queda escrita.
 * Solo corrige lo que tiene una respuesta segura (pagos abiertos y reembolsos); lo demás lo mira una persona.
 */
@Component
@Profile("worker")
public class Reconciler {

    public record Item(UUID paymentId, String providerId, String problem, String detail) {
    }

    public record Report(long runId, LocalDate day, int checked, List<Item> items) {
    }

    private static final Logger log = LoggerFactory.getLogger(Reconciler.class);

    private final JdbcClient jdbc;
    private final PaymentStore store;
    private final PaymentService payments;
    private final Provider provider;
    private final Lookup lookup;

    public Reconciler(JdbcClient jdbc, PaymentStore store, PaymentService payments, Provider provider,
                      Lookup lookup) {
        this.jdbc = jdbc;
        this.store = store;
        this.payments = payments;
        this.provider = provider;
        this.lookup = lookup;
    }

    /** Vacío si otra corrida del mismo día está abierta. */
    public Optional<Report> run(LocalDate day) {
        // Una corrida que murió hace más de 10 minutos se da por cerrada.
        jdbc.sql("""
                UPDATE reconciliation_runs SET finished_at = now()
                WHERE day = :day AND finished_at IS NULL AND started_at < now() - interval '10 minutes'""")
                .param("day", day).update();
        Optional<Long> run = jdbc.sql(
                "INSERT INTO reconciliation_runs (day) VALUES (:day) ON CONFLICT DO NOTHING RETURNING id")
                .param("day", day).query(Long.class).optional();
        if (run.isEmpty()) {
            return Optional.empty();
        }
        try {
            List<Item> items = new ArrayList<>();
            int checked = compare(day, items);
            ledger(items);
            items.forEach(item -> save(run.get(), item));
            jdbc.sql("""
                    UPDATE reconciliation_runs SET finished_at = now(), checked = :c, problems = :p
                    WHERE id = :id""")
                    .param("c", checked).param("p", items.size()).param("id", run.get()).update();
            log.info("Conciliación {}: {} revisados, {} hallazgos", day, checked, items.size());
            return Optional.of(new Report(run.get(), day, checked, items));
        } catch (RuntimeException e) {
            jdbc.sql("UPDATE reconciliation_runs SET finished_at = now() WHERE id = :id")
                    .param("id", run.get()).update();
            throw e;
        }
    }

    private int compare(LocalDate day, List<Item> items) {
        Instant from = day.atStartOfDay(ZoneOffset.UTC).toInstant();
        Instant to = from.plus(1, ChronoUnit.DAYS);
        List<UUID> ids = jdbc.sql("SELECT id FROM payments WHERE created_at >= :from AND created_at < :to")
                .param("from", Timestamp.from(from)).param("to", Timestamp.from(to))
                .query(UUID.class).list();
        // La hora de margen cubre el pago que nosotros creamos a las 23:59 y Stripe registró a las 00:00.
        Map<UUID, ProviderPayment> theirs = new HashMap<>();
        for (ProviderPayment p : provider.list(from.minus(1, ChronoUnit.HOURS), to.plus(1, ChronoUnit.HOURS))) {
            if (p.paymentId() != null) {
                theirs.put(p.paymentId(), p);
            }
        }

        List<Payment> missing = new ArrayList<>();
        for (UUID id : ids) {
            Payment ours = store.get(id);
            ProviderPayment remote = theirs.remove(id);
            if (remote != null) {
                check(ours, remote, items);
            } else if (ours.providerId() != null) {
                missing.add(ours);
            } else if (ours.status() != PaymentStatus.FAILED) {
                items.add(new Item(id, null, "sin_rastro", "Está " + ours.status().db() + " y Stripe no lo lista"));
            }
        }
        for (Lookup.Looked looked : lookup.lookup(missing)) {
            if (looked.found() == null) {
                items.add(new Item(looked.payment().id(), looked.payment().providerId(), "sin_consultar",
                        looked.error()));
            } else {
                check(looked.payment(), looked.found(), items);
            }
        }
        // Lo que queda es de Stripe y no está entre los pagos de este día. Si tampoco está en otro, falta aquí.
        theirs.forEach((id, remote) -> {
            int here = jdbc.sql("SELECT count(*) FROM payments WHERE id = :id")
                    .param("id", id).query(Integer.class).single();
            if (here == 0) {
                items.add(new Item(id, remote.providerId(), "no_existe_aqui",
                        remote.outcome() + " por " + remote.amount()));
            }
        });
        return ids.size();
    }

    private void check(Payment ours, ProviderPayment theirs, List<Item> items) {
        UUID id = ours.id();
        String pi = theirs.providerId();
        if (ours.amount() != theirs.amount() || !ours.currency().equals(theirs.currency())) {
            items.add(new Item(id, pi, "monto_distinto",
                    "Aquí " + ours.amount() + " " + ours.currency()
                            + ", Stripe " + theirs.amount() + " " + theirs.currency()));
            return;
        }
        if (theirs.refunded() > 0 && theirs.refunded() < theirs.amount()) {
            items.add(new Item(id, pi, "reembolso_parcial", "Devuelto " + theirs.refunded()));
        }
        boolean refundMissing = ours.status() == PaymentStatus.SUCCEEDED && theirs.refunded() == ours.amount();
        if ((ours.status().open() && theirs.outcome() != Outcome.PENDING) || refundMissing) {
            Payment after = payments.apply(id, theirs);
            items.add(new Item(id, pi, "resuelto", ours.status().db() + " a " + after.status().db()));
            return;
        }
        boolean charged = theirs.outcome() == Outcome.SUCCEEDED;
        boolean weCharged = ours.status() == PaymentStatus.SUCCEEDED || ours.status() == PaymentStatus.REFUNDED;
        if (ours.status() == PaymentStatus.FAILED && charged) {
            items.add(new Item(id, pi, "cobrado_sin_registrar", "Stripe cobró un pago que damos por fallido"));
        } else if (weCharged && !charged) {
            items.add(new Item(id, pi, "registrado_sin_cobro", "Stripe dice " + theirs.outcome()));
        } else if (ours.status() == PaymentStatus.REFUNDED && theirs.refunded() < ours.amount()) {
            items.add(new Item(id, pi, "reembolso_sin_cobro", "Stripe devolvió " + theirs.refunded()));
        }
    }

    /** Las dos cosas que el ledger tiene que cumplir siempre, se haya conciliado o no. */
    private void ledger(List<Item> items) {
        long total = jdbc.sql("SELECT coalesce(sum(amount), 0)::bigint FROM ledger_entries")
                .query(Long.class).single();
        if (total != 0) {
            items.add(new Item(null, null, "ledger_descuadrado", "La suma de todas las líneas es " + total));
        }
        jdbc.sql("""
                SELECT p.id, p.provider_id FROM payments p
                WHERE p.status IN ('succeeded', 'refunded') AND NOT EXISTS (
                    SELECT 1 FROM ledger_tx t JOIN ledger_entries e ON e.tx_id = t.id
                    WHERE t.payment_id = p.id AND t.kind = 'charge'
                      AND e.account_id = 'provider' AND e.amount = p.amount)""")
                .query((rs, n) -> new Item(rs.getObject(1, UUID.class), rs.getString(2), "sin_asiento",
                        "Pago cobrado sin su asiento"))
                .list()
                .forEach(items::add);
    }

    private void save(long runId, Item item) {
        jdbc.sql("""
                INSERT INTO reconciliation_items (run_id, payment_id, provider_id, problem, detail)
                VALUES (:run, :payment, :provider, :problem, :detail)""")
                .param("run", runId).param("payment", item.paymentId()).param("provider", item.providerId())
                .param("problem", item.problem()).param("detail", String.valueOf(item.detail()))
                .update();
    }
}
