package lab.pasarela;

import static org.assertj.core.api.Assertions.assertThat;

import java.time.LocalDate;
import java.time.ZoneOffset;
import java.util.UUID;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

import lab.pasarela.provider.ProviderPayment;
import lab.pasarela.provider.ProviderPayment.Outcome;
import lab.pasarela.worker.Reconciler;

class ReconciliationTest extends IntegrationTest {

    @Autowired
    Reconciler reconciler;

    private Reconciler.Report reconcile() {
        return reconciler.run(LocalDate.now(ZoneOffset.UTC)).orElseThrow();
    }

    @Test
    void unDiaQueCoincideNoTieneHallazgos() {
        pay(NORTE, UUID.randomUUID(), body(1_000, "pm_card_visa"));
        pay(NORTE, UUID.randomUUID(), body(2_000, "pm_card_chargeDeclined"));

        var report = reconcile();

        assertThat(report.checked()).isEqualTo(2);
        assertThat(report.items()).isEmpty();
    }

    @Test
    void resuelveUnPagoDeResultadoDesconocido() {
        stripe.loseResponse = true;
        pay(NORTE, UUID.randomUUID(), body(1_000, "pm_card_visa"));

        assertThat(reconcile().items()).extracting(Reconciler.Item::problem).containsExactly("resuelto");
        assertThat(count("payments WHERE status = 'succeeded'")).isOne();
        assertThat(count("ledger_tx")).isOne();
    }

    @Test
    void reportaLoQueNoPuedeCorregirSolo() {
        pay(NORTE, UUID.randomUUID(), body(1_000, "pm_card_visa"));
        stripe.charges.replaceAll((id, c) -> new ProviderPayment(c.providerId(), id, c.amount() + 1,
                c.currency(), c.outcome(), null, 0));
        UUID stranger = UUID.randomUUID();
        stripe.charges.put(stranger,
                new ProviderPayment("pi_ajeno", stranger, 700, "usd", Outcome.SUCCEEDED, null, 0));

        assertThat(reconcile().items()).extracting(Reconciler.Item::problem)
                .containsExactlyInAnyOrder("monto_distinto", "no_existe_aqui");
    }
}
