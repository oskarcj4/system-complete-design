package lab.pasarela.idem;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.UUID;

import org.springframework.context.annotation.Profile;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Repository;
import org.springframework.transaction.support.TransactionTemplate;

import lab.pasarela.payment.NewPayment;
import lab.pasarela.payment.PaymentStore;

@Repository
@Profile("api")
public class IdempotencyKeys {

    private record Row(byte[] requestHash, UUID paymentId, Integer responseStatus, String responseBody) {
    }

    private final JdbcClient jdbc;
    private final PaymentStore store;
    private final TransactionTemplate tx;

    public IdempotencyKeys(JdbcClient jdbc, PaymentStore store, TransactionTemplate tx) {
        this.jdbc = jdbc;
        this.store = store;
        this.tx = tx;
    }

    /** La clave y el pago nacen en la misma transacción. */
    public Begin begin(long merchantId, UUID key, NewPayment payment) {
        byte[] hash = hash(payment);
        return tx.execute(status -> {
            UUID id = jdbc.sql("SELECT uuidv7()").query(UUID.class).single();
            // Si otra transacción insertó la misma clave y no terminó, este INSERT espera a que haga COMMIT.
            int inserted = jdbc.sql("""
                    INSERT INTO idempotency_keys (merchant_id, idem_key, request_hash, payment_id, locked_until)
                    VALUES (:m, :k, :hash, :payment, now() + interval '60 seconds')
                    ON CONFLICT DO NOTHING""")
                    .param("m", merchantId).param("k", key).param("hash", hash).param("payment", id)
                    .update();
            if (inserted == 1) {
                store.insert(id, merchantId, payment);
                return new Begin.Run(id);
            }
            Row row = jdbc.sql("""
                    SELECT request_hash, payment_id, response_status, response_body
                    FROM idempotency_keys WHERE merchant_id = :m AND idem_key = :k""")
                    .param("m", merchantId).param("k", key)
                    .query((rs, n) -> new Row(rs.getBytes(1), rs.getObject(2, UUID.class),
                            rs.getObject(3, Integer.class), rs.getString(4)))
                    .single();
            if (!MessageDigest.isEqual(row.requestHash(), hash)) {
                return new Begin.Mismatch();
            }
            if (row.responseStatus() != null) {
                return new Begin.Replay(row.responseStatus(), row.responseBody());
            }
            // Sin respuesta guardada: o alguien la está ejecutando, o murió a medias y su lease venció.
            int taken = jdbc.sql("""
                    UPDATE idempotency_keys SET locked_until = now() + interval '60 seconds'
                    WHERE merchant_id = :m AND idem_key = :k AND response_status IS NULL
                      AND (locked_until IS NULL OR locked_until < now())""")
                    .param("m", merchantId).param("k", key).update();
            return taken == 1 ? new Begin.Run(row.paymentId()) : new Begin.InProgress();
        });
    }

    public void finish(long merchantId, UUID key, int status, String body) {
        jdbc.sql("""
                UPDATE idempotency_keys SET response_status = :s, response_body = :b, locked_until = NULL
                WHERE merchant_id = :m AND idem_key = :k""")
                .param("s", status).param("b", body).param("m", merchantId).param("k", key).update();
    }

    public void release(long merchantId, UUID key) {
        jdbc.sql("UPDATE idempotency_keys SET locked_until = NULL WHERE merchant_id = :m AND idem_key = :k")
                .param("m", merchantId).param("k", key).update();
    }

    /** SHA-256 de los campos en orden fijo. Los campos no admiten saltos de línea: no hay dos lecturas posibles. */
    static byte[] hash(NewPayment p) {
        String canonical = String.join("\n", "POST /v1/payments", p.orderRef(), Long.toString(p.amount()),
                p.currency(), p.paymentMethod());
        try {
            return MessageDigest.getInstance("SHA-256").digest(canonical.getBytes(StandardCharsets.UTF_8));
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);
        }
    }
}
