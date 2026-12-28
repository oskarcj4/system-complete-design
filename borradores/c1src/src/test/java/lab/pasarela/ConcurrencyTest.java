package lab.pasarela;

import static org.assertj.core.api.Assertions.assertThat;

import java.time.LocalDate;
import java.time.ZoneOffset;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.Callable;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.CyclicBarrier;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.Timeout;
import org.springframework.beans.factory.annotation.Autowired;

import lab.pasarela.payment.PaymentService;
import lab.pasarela.provider.ProviderPayment;
import lab.pasarela.worker.Reconciler;

/** N hilos a la vez. El @Timeout convierte un deadlock en una prueba roja en lugar de una prueba colgada. */
@Timeout(value = 60, unit = TimeUnit.SECONDS)
class ConcurrencyTest extends IntegrationTest {

    @Autowired
    PaymentService payments;
    @Autowired
    Reconciler reconciler;

    /** Arranca todas las tareas en el mismo instante y devuelve sus resultados. */
    private static <T> List<T> together(int n, Callable<T> task) throws Exception {
        CyclicBarrier barrier = new CyclicBarrier(n);
        try (var executor = Executors.newVirtualThreadPerTaskExecutor()) {
            List<Future<T>> futures = new ArrayList<>();
            for (int i = 0; i < n; i++) {
                futures.add(executor.submit(() -> {
                    barrier.await(10, TimeUnit.SECONDS);
                    return task.call();
                }));
            }
            List<T> out = new ArrayList<>();
            for (Future<T> f : futures) {
                out.add(f.get(30, TimeUnit.SECONDS));
            }
            return out;
        }
    }

    @Test
    void ochoClicsConLaMismaClaveSonUnCobro() throws Exception {
        UUID key = UUID.randomUUID();

        List<Integer> statuses = together(8,
                () -> pay(NORTE, key, body(1_000, "pm_card_visa")).getResponse().getStatus());

        assertThat(statuses).allMatch(s -> s == 201 || s == 409);
        assertThat(count("payments")).isOne();
        assertThat(stripe.created.get()).isOne();
        assertThat(count("ledger_tx")).isOne();
    }

    @Test
    void webhookResolverYConciliacionALaVezDejanUnSoloAsiento() throws Exception {
        stripe.loseResponse = true;
        UUID id = UUID.fromString(json(pay(NORTE, UUID.randomUUID(), body(1_000, "pm_card_visa")), "$.id"));
        ProviderPayment real = stripe.charges.get(id);

        together(8, () -> payments.apply(id, real));

        assertThat(count("ledger_tx")).isOne();
        assertThat(count("webhook_deliveries")).isOne();
    }

    @Test
    void dosConciliacionesDelMismoDiaNoCorrenALaVez() throws Exception {
        pay(NORTE, UUID.randomUUID(), body(1_000, "pm_card_visa"));
        CountDownLatch inside = new CountDownLatch(1);
        CountDownLatch release = new CountDownLatch(1);
        stripe.beforeList = () -> {
            inside.countDown();
            try {
                release.await(20, TimeUnit.SECONDS);
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            }
        };
        LocalDate today = LocalDate.now(ZoneOffset.UTC);
        try (var executor = Executors.newVirtualThreadPerTaskExecutor()) {
            var first = executor.submit(() -> reconciler.run(today));
            assertThat(inside.await(10, TimeUnit.SECONDS)).isTrue();

            assertThat(reconciler.run(today)).isEmpty();        // la segunda se va sin hacer nada

            release.countDown();
            assertThat(first.get(20, TimeUnit.SECONDS)).isPresent();
        }
    }
}
