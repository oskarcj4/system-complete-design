package lab.pasarela;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.UUID;

import org.junit.jupiter.api.Test;

class IdempotencyTest extends IntegrationTest {

    @Test
    void laMismaClaveRepiteLaRespuestaYNoCobraOtraVez() {
        UUID key = UUID.randomUUID();
        var first = pay(NORTE, key, body(1_000, "pm_card_visa"));
        var second = pay(NORTE, key, body(1_000, "pm_card_visa"));

        assertThat(json(second, "$.id")).isEqualTo(json(first, "$.id"));
        assertThat(second).headers().containsEntry("Idempotent-Replayed", java.util.List.of("true"));
        assertThat(stripe.created.get()).isOne();
        assertThat(count("payments")).isOne();
    }

    @Test
    void laMismaClaveConOtroMontoEs422() {
        UUID key = UUID.randomUUID();
        pay(NORTE, key, body(1_000, "pm_card_visa"));

        assertThat(pay(NORTE, key, body(2_000, "pm_card_visa"))).hasStatus(422);
    }

    @Test
    void trasUnTimeoutElReintentoAveriguaSinCobrarDeNuevo() {
        UUID key = UUID.randomUUID();
        stripe.loseResponse = true;
        var first = pay(NORTE, key, body(1_000, "pm_card_visa"));
        assertThat(first).hasStatus(202);
        assertThat(json(first, "$.status")).isEqualTo("unknown");
        assertThat(count("ledger_tx")).isZero();

        stripe.loseResponse = false;
        var second = pay(NORTE, key, body(1_000, "pm_card_visa"));

        assertThat(second).hasStatus(201);
        assertThat(json(second, "$.status")).isEqualTo("succeeded");
        assertThat(stripe.created.get()).isOne();
        assertThat(count("ledger_tx")).isOne();
    }
}
