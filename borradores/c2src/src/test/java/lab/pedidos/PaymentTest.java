package lab.pedidos;

import static org.assertj.core.api.Assertions.assertThat;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

import lab.pedidos.pay.PaymentReconciler;

class PaymentTest extends IntegrationTest {

    @Autowired
    private PaymentReconciler reconciler;

    private long charges() {
        return count("SELECT count(*) FROM provider_charges WHERE approved");
    }

    @Test
    void repeatingTheSameKeyChargesOnce() {
        long id = newOrder("ana");
        var first = pay("ana", id, "clave-1", "tok_ok");
        var second = pay("ana", id, "clave-1", "tok_ok");

        assertThat(first).hasStatusOk();
        assertThat(second).hasStatusOk();
        assertThat(read(second, "$.paymentId")).isEqualTo(read(first, "$.paymentId"));
        assertThat(charges()).isEqualTo(1);
        assertThat(status(id)).isEqualTo("PAID");
        assertThat(count("SELECT count(*) FROM outbox WHERE type = 'order.paid'")).isEqualTo(1);
    }

    @Test
    void theSameKeyWithOtherDataIsAnError() {
        long id = newOrder("ana");
        pay("ana", id, "clave-1", "tok_ok");
        assertThat(pay("ana", id, "clave-1", "tok_declined")).hasStatus(422);
        assertThat(pay("ana", id, "clave-2", "tok_ok")).hasStatus(409);
        assertThat(charges()).isEqualTo(1);
    }

    @Test
    void aDeclineAllowsAnotherAttempt() {
        long id = newOrder("ana");
        assertThat(pay("ana", id, "clave-1", "tok_declined")).hasStatus(402);
        assertThat(status(id)).isEqualTo("CREATED");
        assertThat(pay("ana", id, "clave-2", "tok_ok")).hasStatusOk();
        assertThat(status(id)).isEqualTo("PAID");
    }

    @Test
    void afterATimeoutTheRetryFindsTheChargeThatAlreadyHappened() {
        long id = newOrder("ana");
        assertThat(pay("ana", id, "clave-1", "tok_timeout")).hasStatus(202);
        assertThat(status(id)).isEqualTo("CREATED");
        assertThat(charges()).isEqualTo(1);

        assertThat(pay("ana", id, "clave-1", "tok_timeout")).hasStatusOk();
        assertThat(status(id)).isEqualTo("PAID");
        assertThat(charges()).isEqualTo(1);
    }

    @Test
    void theReconcilerSettlesAPaymentNobodyRetried() {
        long id = newOrder("ana");
        pay("ana", id, "clave-1", "tok_timeout");
        jdbc.sql("UPDATE payments SET created_at = now() - interval '1 minute'").update();

        reconciler.run();

        assertThat(status(id)).isEqualTo("PAID");
    }

    @Test
    void nobodyPaysSomeoneElsesOrder() {
        long id = newOrder("ana");
        assertThat(pay("beto", id, "clave-1", "tok_ok")).hasStatus(404);
    }
}
