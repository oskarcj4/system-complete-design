package lab.cobros.worker;

import java.net.InetAddress;
import java.net.UnknownHostException;

import org.springframework.context.annotation.Profile;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Component;
import org.springframework.transaction.support.TransactionTemplate;

import lab.cobros.CobrosProps;
import lab.cobros.Event;

/** El efecto de un evento y la marca de "procesado", en la misma transacción. */
@Component
@Profile("worker")
public class Processor {

    public enum Result { APPLIED, DUPLICATE }

    private record Customer(int priceCents, long appliedVersion) {
    }

    private final JdbcClient jdbc;
    private final TransactionTemplate tx;
    private final CobrosProps props;
    private final String worker = hostName();

    public Processor(JdbcClient jdbc, TransactionTemplate tx, CobrosProps props) {
        this.jdbc = jdbc;
        this.tx = tx;
        this.props = props;
    }

    public Result process(String consumer, Event event) {
        failIfPlanned(event);
        return tx.execute(status -> {
            if (props.dedupe() && !claim(consumer, event.eventId())) {
                return Result.DUPLICATE;
            }
            pause(props.processMs());
            Customer customer = lock(event.customerId());
            if (props.orderGuard() && event.version() > customer.appliedVersion() + 1) {
                throw new OutOfOrderException(event, customer.appliedVersion());
            }
            apply(event, customer);
            jdbc.sql("UPDATE customers SET applied_version = greatest(applied_version, :v) WHERE id = :id")
                    .param("v", event.version()).param("id", event.customerId()).update();
            return Result.APPLIED;
        });
    }

    /** true si este grupo no había visto el evento. Otro proceso con el mismo evento espera acá. */
    private boolean claim(String consumer, String eventId) {
        return jdbc.sql("""
                INSERT INTO processed_events (consumer, event_id) VALUES (:consumer, :event)
                ON CONFLICT DO NOTHING""")
                .param("consumer", consumer).param("event", eventId).update() == 1;
    }

    private Customer lock(String id) {
        return jdbc.sql("SELECT price_cents, applied_version FROM customers WHERE id = :id FOR UPDATE")
                .param("id", id)
                .query((rs, n) -> new Customer(rs.getInt(1), rs.getLong(2)))
                .optional()
                .orElseThrow(() -> new IllegalArgumentException("cliente desconocido: " + id));
    }

    private void apply(Event event, Customer customer) {
        switch (event.type()) {
            case Event.PRICE_CHANGED -> jdbc.sql("UPDATE customers SET price_cents = :price WHERE id = :id")
                    .param("price", event.priceCents()).param("id", event.customerId()).update();
            case Event.CHARGE_DUE -> jdbc.sql("""
                    INSERT INTO charges (customer_id, period, amount_cents, event_id, version, worker)
                    VALUES (:customer, :period, :amount, :event, :version, :worker)""")
                    .param("customer", event.customerId()).param("period", event.period())
                    .param("amount", customer.priceCents()).param("event", event.eventId())
                    .param("version", event.version()).param("worker", worker).update();
            default -> throw new IllegalArgumentException("tipo desconocido: " + event.type());
        }
    }

    /** El banco de mentira. Descuenta fuera de la transacción del cobro: el rollback no lo devuelve. */
    private void failIfPlanned(Event event) {
        boolean planned = jdbc.sql("""
                UPDATE faults SET remaining = CASE WHEN remaining > 0 THEN remaining - 1 ELSE remaining END
                WHERE customer_id = :customer AND event_type = :type AND remaining <> 0
                RETURNING remaining""")
                .param("customer", event.customerId()).param("type", event.type())
                .query(Integer.class).optional().isPresent();
        if (planned) {
            throw new IllegalStateException("el banco no respondió para " + event.customerId());
        }
    }

    private static void pause(long millis) {
        if (millis <= 0) {
            return;
        }
        try {
            Thread.sleep(millis);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new IllegalStateException("interrumpido", e);
        }
    }

    private static String hostName() {
        try {
            return InetAddress.getLocalHost().getHostName();
        } catch (UnknownHostException e) {
            return "desconocido";
        }
    }
}
