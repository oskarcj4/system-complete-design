package lab.pasarela;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.UUID;

import org.junit.jupiter.api.Test;

class PaymentFlowTest extends IntegrationTest {

    @Test
    void unPagoAprobadoDejaUnAsientoQueSumaCero() {
        var result = pay(NORTE, UUID.randomUUID(), body(10_000, "pm_card_visa"));

        assertThat(result).hasStatus(201);
        assertThat(json(result, "$.status")).isEqualTo("succeeded");
        assertThat(balanceOf("provider")).isEqualTo(10_000);
        assertThat(balanceOf("merchant:1")).isEqualTo(-9_650);      // 3.50 % de 10000 son 350
        assertThat(balanceOf("fees")).isEqualTo(-350);
        assertThat(count("webhook_deliveries")).isOne();
    }

    @Test
    void unRechazoNoTocaElLedger() {
        var result = pay(NORTE, UUID.randomUUID(), body(10_000, "pm_card_chargeDeclined"));

        assertThat(json(result, "$.status")).isEqualTo("failed");
        assertThat(json(result, "$.failure_code")).isEqualTo("card_declined");
        assertThat(count("ledger_tx")).isZero();
    }

    @Test
    void unMontoConDecimalesSeRechaza() {
        var result = pay(NORTE, UUID.randomUUID(),
                "{\"order_ref\":\"p\",\"amount\":10.99,\"currency\":\"usd\",\"payment_method\":\"pm_card_visa\"}");

        assertThat(result).hasStatus(400);
        assertThat(count("payments")).isZero();
    }

    @Test
    void sinClaveNoHayAccesoYElPagoDeOtroNoExiste() {
        String id = json(pay(NORTE, UUID.randomUUID(), body(500, "pm_card_visa")), "$.id");

        assertThat(mvc.get().uri("/v1/payments/" + id).exchange()).hasStatus(401);
        assertThat(mvc.get().uri("/v1/payments/" + id).header("Authorization", SUR).exchange()).hasStatus(404);
    }

    @Test
    void elReembolsoInvierteElAsientoUnaSolaVez() {
        String id = json(pay(NORTE, UUID.randomUUID(), body(10_000, "pm_card_visa")), "$.id");

        for (int i = 0; i < 2; i++) {
            var refund = mvc.post().uri("/v1/payments/" + id + "/refund").header("Authorization", NORTE).exchange();
            assertThat(refund).hasStatus(200);
            assertThat(json(refund, "$.status")).isEqualTo("refunded");
        }
        assertThat(count("ledger_tx")).isEqualTo(2);
        assertThat(balanceOf("provider")).isZero();
        assertThat(balanceOf("merchant:1")).isZero();
        assertThat(balanceOf("fees")).isZero();
    }
}
