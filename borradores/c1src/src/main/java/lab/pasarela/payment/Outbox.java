package lab.pasarela.payment;

import java.util.UUID;

import org.springframework.context.annotation.Profile;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Repository;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

import tools.jackson.databind.json.JsonMapper;

/** El aviso al comercio se guarda en la misma transacción que el cambio de estado; lo manda el worker después. */
@Repository
@Profile({"api", "worker"})
@Transactional(propagation = Propagation.MANDATORY)
public class Outbox {

    public record Event(UUID id, String type, PaymentView payment) {
    }

    private final JdbcClient jdbc;
    private final JsonMapper json;

    public Outbox(JdbcClient jdbc, JsonMapper json) {
        this.jdbc = jdbc;
        this.json = json;
    }

    public void enqueue(Payment p, String type) {
        UUID id = jdbc.sql("SELECT uuidv7()").query(UUID.class).single();
        jdbc.sql("""
                INSERT INTO webhook_deliveries (id, merchant_id, payment_id, type, payload)
                VALUES (:id, :merchant, :payment, :type, :payload)""")
                .param("id", id).param("merchant", p.merchantId()).param("payment", p.id())
                .param("type", type)
                .param("payload", json.writeValueAsString(new Event(id, type, PaymentView.of(p))))
                .update();
    }
}
