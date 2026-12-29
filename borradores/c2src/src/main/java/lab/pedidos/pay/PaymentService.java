package lab.pedidos.pay;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;
import java.util.Optional;
import java.util.UUID;

import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Service;
import org.springframework.transaction.support.TransactionTemplate;

import lab.pedidos.order.Order;
import lab.pedidos.order.OrderService;
import lab.pedidos.order.Outbox;
import lab.pedidos.tracking.Publisher;
import lab.pedidos.web.ApiError;

/**
 * Cobrar en tres pasos: anotar la intención (transacción corta), llamar al proveedor (sin transacción)
 * y asentar el resultado (otra transacción corta). Ninguna conexión espera a la red de otra empresa.
 */
@Service
public class PaymentService {

    public record Payment(UUID id, long orderId, String requestHash, int amountCents, String status) {
    }

    private static final String SELECT = "SELECT id, order_id, request_hash, amount_cents, status FROM payments ";

    private final JdbcClient jdbc;
    private final TransactionTemplate tx;
    private final PaymentProvider provider;
    private final OrderService orders;
    private final Outbox outbox;
    private final Publisher publisher;

    public PaymentService(JdbcClient jdbc, TransactionTemplate tx, PaymentProvider provider, OrderService orders,
                          Outbox outbox, Publisher publisher) {
        this.jdbc = jdbc;
        this.tx = tx;
        this.provider = provider;
        this.orders = orders;
        this.outbox = outbox;
        this.publisher = publisher;
    }

    public Payment pay(long orderId, String customer, String idemKey, String token) {
        if (idemKey == null || idemKey.isBlank() || idemKey.length() > 100) {
            throw ApiError.badRequest("Falta la cabecera Idempotency-Key");
        }
        if (token == null || token.isBlank()) {
            throw ApiError.badRequest("Falta el token de pago");
        }
        String hash = hash(orderId + "|" + token);
        Payment payment = tx.execute(s -> begin(orderId, customer, idemKey, hash));
        if (!payment.status().equals("PENDING")) {
            return payment;
        }
        try {
            boolean approved = provider.charge(payment.id().toString(), payment.amountCents(), token);
            settle(payment.id(), approved);
        } catch (PaymentProvider.ProviderTimeout unknown) {
            // No se sabe si cobró. Se queda PENDING: lo resuelve un reintento o el conciliador.
        }
        return byId(payment.id());
    }

    private Payment begin(long orderId, String customer, String idemKey, String hash) {
        Order order = orders.find(orderId);
        if (!order.customerId().equals(customer)) {
            throw ApiError.notFound("El pedido");
        }
        Optional<Payment> seen = byKey(customer, idemKey);
        if (seen.isEmpty()) {
            if (!order.status().equals("CREATED")) {
                throw ApiError.conflict("already_paid", "El pedido ya está pagado");
            }
            // Si otra petición llegó primero, el índice único la hace esperar aquí y el INSERT no hace nada.
            jdbc.sql("""
                    INSERT INTO payments (id, order_id, customer_id, idem_key, request_hash, amount_cents)
                    VALUES (:id, :order, :customer, :key, :hash, :amount)
                    ON CONFLICT DO NOTHING
                    """).param("id", UUID.randomUUID()).param("order", orderId).param("customer", customer)
                    .param("key", idemKey).param("hash", hash).param("amount", order.totalCents()).update();
            seen = byKey(customer, idemKey);
        }
        Payment payment = seen.orElseThrow(() ->
                ApiError.conflict("payment_in_progress", "Ya hay un pago en curso para este pedido"));
        if (!payment.requestHash().equals(hash)) {
            throw new ApiError(HttpStatus.UNPROCESSABLE_CONTENT, "key_reused",
                    "Esa Idempotency-Key ya se usó con otros datos");
        }
        return payment;
    }

    /** Lo llaman la petición y el conciliador. El WHERE status = 'PENDING' hace que solo uno asiente. */
    public void settle(UUID paymentId, boolean approved) {
        Order paid = tx.execute(s -> {
            int rows = jdbc.sql("UPDATE payments SET status = :st WHERE id = :id AND status = 'PENDING'")
                    .param("st", approved ? "SUCCEEDED" : "DECLINED").param("id", paymentId).update();
            if (rows == 0 || !approved) {
                return null;
            }
            long orderId = byId(paymentId).orderId();
            jdbc.sql("""
                    UPDATE orders SET status = 'PAID', paid_at = now(), version = version + 1
                    WHERE id = :id AND status = 'CREATED'
                    """).param("id", orderId).update();
            outbox.add(orderId, "order.paid");
            return orders.find(orderId);
        });
        if (paid != null) {
            publisher.status(paid);
        }
    }

    private Optional<Payment> byKey(String customer, String key) {
        return jdbc.sql(SELECT + "WHERE customer_id = :c AND idem_key = :k")
                .param("c", customer).param("k", key).query(Payment.class).optional();
    }

    private Payment byId(UUID id) {
        return jdbc.sql(SELECT + "WHERE id = :id").param("id", id).query(Payment.class).single();
    }

    private static String hash(String text) {
        try {
            return HexFormat.of().formatHex(
                    MessageDigest.getInstance("SHA-256").digest(text.getBytes(StandardCharsets.UTF_8)));
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);
        }
    }
}
