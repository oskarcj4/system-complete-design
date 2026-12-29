package lab.pasarela;

import static org.assertj.core.api.Assertions.assertThatThrownBy;

import java.util.UUID;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.transaction.support.TransactionTemplate;

/** Lo que la base rechaza aunque el código se equivoque. */
class LedgerTest extends IntegrationTest {

    @Autowired
    TransactionTemplate tx;

    private UUID paid() {
        return UUID.fromString(json(pay(NORTE, UUID.randomUUID(), body(1_000, "pm_card_visa")), "$.id"));
    }

    private void entry(long ledgerTx, String account, long amount) {
        jdbc.sql("INSERT INTO ledger_entries (tx_id, account_id, amount, currency) VALUES (:t, :a, :m, 'usd')")
                .param("t", ledgerTx).param("a", account).param("m", amount).update();
    }

    @Test
    void unAsientoDescuadradoNoLlegaAlCommit() {
        UUID payment = paid();

        assertThatThrownBy(() -> tx.executeWithoutResult(s -> {
            long id = jdbc.sql("INSERT INTO ledger_tx (payment_id, kind) VALUES (:p, 'refund') RETURNING id")
                    .param("p", payment).query(Long.class).single();
            entry(id, "provider", -1_000);
            entry(id, "merchant:1", 999);        // falta un centavo
        })).hasStackTraceContaining("descuadrado");
    }

    @Test
    void elLedgerNoSeEditaNiSeBorra() {
        paid();

        assertThatThrownBy(() -> jdbc.sql("UPDATE ledger_entries SET amount = 1").update())
                .hasStackTraceContaining("no se edita");
        assertThatThrownBy(() -> jdbc.sql("DELETE FROM ledger_tx").update())
                .hasStackTraceContaining("no se edita");
    }

    @Test
    void unPagoNoVuelveAtrasNiCambiaDeMonto() {
        UUID payment = paid();

        assertThatThrownBy(() -> jdbc.sql("UPDATE payments SET status = 'pending' WHERE id = :p")
                .param("p", payment).update()).hasStackTraceContaining("transición no permitida");
        assertThatThrownBy(() -> jdbc.sql("UPDATE payments SET amount = 1000000 WHERE id = :p")
                .param("p", payment).update()).hasStackTraceContaining("no cambian");
    }

    @Test
    void elRolDeLaApiNoPuedeBorrarPagos() {
        assertThatThrownBy(() -> tx.executeWithoutResult(s -> {
            jdbc.sql("SET LOCAL ROLE pasarela_api").update();
            jdbc.sql("DELETE FROM payments").update();
        })).hasStackTraceContaining("permission denied");
    }
}
