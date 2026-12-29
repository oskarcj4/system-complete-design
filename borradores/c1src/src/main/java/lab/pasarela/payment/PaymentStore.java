package lab.pasarela.payment;

import java.sql.ResultSet;
import java.sql.SQLException;
import java.util.Optional;
import java.util.UUID;

import org.springframework.context.annotation.Profile;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Repository;

/** Todo el SQL de la tabla payments. */
@Repository
@Profile({"api", "worker"})
public class PaymentStore {

    private static final String SELECT = """
            SELECT id, merchant_id, order_ref, amount, currency, payment_method, status, provider_id, failure_code
            FROM payments WHERE id = :id""";

    private final JdbcClient jdbc;

    public PaymentStore(JdbcClient jdbc) {
        this.jdbc = jdbc;
    }

    public void insert(UUID id, long merchantId, NewPayment n) {
        jdbc.sql("""
                INSERT INTO payments (id, merchant_id, order_ref, amount, currency, payment_method)
                VALUES (:id, :merchant, :ref, :amount, :currency, :pm)""")
                .param("id", id).param("merchant", merchantId).param("ref", n.orderRef())
                .param("amount", n.amount()).param("currency", n.currency()).param("pm", n.paymentMethod())
                .update();
    }

    public Payment get(UUID id) {
        return jdbc.sql(SELECT).param("id", id).query(PaymentStore::map).single();
    }

    /** Bloquea la fila hasta el COMMIT: quien quiera cambiar el mismo pago espera su turno. */
    public Payment lock(UUID id) {
        return jdbc.sql(SELECT + " FOR UPDATE").param("id", id).query(PaymentStore::map).single();
    }

    /** Siempre con el comercio en el WHERE: el pago de otro no existe para ti. */
    public static Optional<Payment> find(JdbcClient db, UUID id, long merchantId) {
        return db.sql(SELECT + " AND merchant_id = :merchant")
                .param("id", id).param("merchant", merchantId)
                .query(PaymentStore::map).optional();
    }

    public Optional<Payment> find(UUID id, long merchantId) {
        return find(jdbc, id, merchantId);
    }

    public void succeed(UUID id, String providerId) {
        jdbc.sql("UPDATE payments SET status = 'succeeded', provider_id = :pid, updated_at = now() WHERE id = :id")
                .param("pid", providerId).param("id", id).update();
    }

    public void fail(UUID id, String providerId, String failureCode) {
        jdbc.sql("""
                UPDATE payments SET status = 'failed', provider_id = coalesce(CAST(:pid AS text), provider_id),
                       failure_code = :code, updated_at = now() WHERE id = :id""")
                .param("pid", providerId).param("code", failureCode).param("id", id).update();
    }

    /** Solo si sigue abierto: si el webhook ya lo resolvió, no se pisa. */
    public int markUnknown(UUID id, String providerId) {
        return jdbc.sql("""
                UPDATE payments SET status = 'unknown', provider_id = coalesce(CAST(:pid AS text), provider_id),
                       updated_at = now()
                WHERE id = :id AND status IN ('pending', 'unknown')""")
                .param("pid", providerId).param("id", id).update();
    }

    public void refunded(UUID id) {
        jdbc.sql("UPDATE payments SET status = 'refunded', updated_at = now() WHERE id = :id")
                .param("id", id).update();
    }

    private static Payment map(ResultSet rs, int row) throws SQLException {
        return new Payment(rs.getObject("id", UUID.class), rs.getLong("merchant_id"), rs.getString("order_ref"),
                rs.getLong("amount"), rs.getString("currency"), rs.getString("payment_method"),
                PaymentStatus.fromDb(rs.getString("status")), rs.getString("provider_id"),
                rs.getString("failure_code"));
    }
}
