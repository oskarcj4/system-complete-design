package lab.cobros.api;

import java.util.UUID;

import org.springframework.context.annotation.Profile;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Component;
import org.springframework.transaction.support.TransactionTemplate;

import lab.cobros.Event;

/** Da a cada hecho su número dentro del cliente. Pedir dos veces el mismo cobro devuelve el mismo evento. */
@Component
@Profile("api")
public class EventIssuer {

    private final JdbcClient jdbc;
    private final TransactionTemplate tx;

    public EventIssuer(JdbcClient jdbc, TransactionTemplate tx) {
        this.jdbc = jdbc;
        this.tx = tx;
    }

    public Event chargeDue(String customerId, String period) {
        String eventId = "cobro:" + customerId + ":" + period;
        return new Event(eventId, Event.CHARGE_DUE, customerId, number(customerId, eventId), period, null);
    }

    public Event priceChanged(String customerId, int priceCents) {
        String eventId = "precio:" + customerId + ":" + UUID.randomUUID();
        return new Event(eventId, Event.PRICE_CHANGED, customerId, number(customerId, eventId), null, priceCents);
    }

    private long number(String customerId, String eventId) {
        return tx.execute(status -> {
            long last = jdbc.sql("SELECT issued_version FROM customers WHERE id = :id FOR UPDATE")
                    .param("id", customerId).query(Long.class).optional()
                    .orElseThrow(() -> new UnknownCustomerException(customerId));
            var known = jdbc.sql("SELECT version FROM issued_events WHERE event_id = :event")
                    .param("event", eventId).query(Long.class).optional();
            if (known.isPresent()) {
                return known.get();
            }
            long next = last + 1;
            jdbc.sql("INSERT INTO issued_events (event_id, customer_id, version) VALUES (:event, :id, :v)")
                    .param("event", eventId).param("id", customerId).param("v", next).update();
            jdbc.sql("UPDATE customers SET issued_version = :v WHERE id = :id")
                    .param("v", next).param("id", customerId).update();
            return next;
        });
    }
}
