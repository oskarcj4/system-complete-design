package lab.pasarela.payment;

import org.springframework.context.annotation.Profile;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Repository;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

/**
 * El ledger de doble entrada. MANDATORY: un asiento solo se escribe dentro de la transacción que cambia el
 * estado del pago. O quedan las dos cosas o ninguna.
 */
@Repository
@Profile({"api", "worker"})
@Transactional(propagation = Propagation.MANDATORY)
public class Ledger {

    private final JdbcClient jdbc;

    public Ledger(JdbcClient jdbc) {
        this.jdbc = jdbc;
    }

    /** Comisión en centavos, redondeada al centavo más cercano (la mitad hacia arriba). Solo enteros. */
    public static long fee(long amount, int feeBps) {
        return (Math.multiplyExact(amount, (long) feeBps) + 5_000) / 10_000;
    }

    public void charge(Payment p) {
        int bps = jdbc.sql("SELECT fee_bps FROM merchants WHERE id = :id")
                .param("id", p.merchantId()).query(Integer.class).single();
        long fee = fee(p.amount(), bps);
        long tx = open(p, "charge");
        line(tx, "provider", p.amount(), p.currency());                              // Stripe nos debe todo
        line(tx, "merchant:" + p.merchantId(), -(p.amount() - fee), p.currency());   // debemos al comercio
        if (fee > 0) {
            line(tx, "fees", -fee, p.currency());                                    // lo nuestro
        }
    }

    /** El reembolso es el cobro al revés, línea por línea: devuelve también la comisión, sin recalcular nada. */
    public void refund(Payment p) {
        long tx = open(p, "refund");
        int lines = jdbc.sql("""
                INSERT INTO ledger_entries (tx_id, account_id, amount, currency)
                SELECT :tx, e.account_id, -e.amount, e.currency
                FROM ledger_entries e JOIN ledger_tx t ON t.id = e.tx_id
                WHERE t.payment_id = :payment AND t.kind = 'charge'""")
                .param("tx", tx).param("payment", p.id()).update();
        if (lines == 0) {
            throw new IllegalStateException("No hay cobro que reembolsar para " + p.id());
        }
    }

    private long open(Payment p, String kind) {
        // UNIQUE (payment_id, kind): un segundo asiento del mismo tipo hace fallar toda la transacción.
        return jdbc.sql("INSERT INTO ledger_tx (payment_id, kind) VALUES (:payment, :kind) RETURNING id")
                .param("payment", p.id()).param("kind", kind).query(Long.class).single();
    }

    private void line(long tx, String account, long amount, String currency) {
        jdbc.sql("INSERT INTO ledger_entries (tx_id, account_id, amount, currency) VALUES (:tx, :a, :m, :c)")
                .param("tx", tx).param("a", account).param("m", amount).param("c", currency).update();
    }
}
