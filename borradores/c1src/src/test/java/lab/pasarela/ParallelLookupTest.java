package lab.pasarela;

import static org.assertj.core.api.Assertions.assertThat;

import java.time.Duration;
import java.time.Instant;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.function.Function;
import java.util.stream.IntStream;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.Timeout;

import lab.pasarela.payment.Payment;
import lab.pasarela.payment.PaymentStatus;
import lab.pasarela.provider.Provider;
import lab.pasarela.provider.ProviderPayment;
import lab.pasarela.worker.Lookup;
import lab.pasarela.worker.ParallelLookup;
import lab.pasarela.worker.SequentialLookup;

/** Sin Spring ni base: solo los hilos. */
@Timeout(value = 30, unit = TimeUnit.SECONDS)
class ParallelLookupTest {

    private static List<Payment> payments(int n) {
        return IntStream.range(0, n).mapToObj(i -> new Payment(UUID.randomUUID(), 1, "p" + i, 100, "usd",
                "pm_x", PaymentStatus.UNKNOWN, "pi_" + i, null)).toList();
    }

    private static Provider answering(Function<String, ProviderPayment> retrieve) {
        return new Provider() {
            public ProviderPayment charge(Payment p) {
                throw new UnsupportedOperationException();
            }

            public ProviderPayment retrieve(String id) {
                return retrieve.apply(id);
            }

            public List<ProviderPayment> list(Instant from, Instant to) {
                throw new UnsupportedOperationException();
            }

            public ProviderPayment refund(Payment p) {
                throw new UnsupportedOperationException();
            }
        };
    }

    private static ProviderPayment found(String id) {
        return new ProviderPayment(id, null, 100, "usd", ProviderPayment.Outcome.SUCCEEDED, null, 0);
    }

    @Test
    void daLoMismoQueLaSecuencialYEnElMismoOrden() {
        List<Payment> in = payments(250);                          // tres lotes
        Provider provider = answering(id -> {
            if (id.equals("pi_7")) {
                throw new IllegalStateException("caído");
            }
            return found(id);
        });

        List<Lookup.Looked> sequential = new SequentialLookup(provider).lookup(in);
        List<Lookup.Looked> parallel = new ParallelLookup(provider, 8, Duration.ofSeconds(5)).lookup(in);

        assertThat(parallel).isEqualTo(sequential);
    }

    @Test
    void nuncaHayMasConsultasALaVezQueElLimite() {
        AtomicInteger now = new AtomicInteger();
        AtomicInteger max = new AtomicInteger();
        Provider provider = answering(id -> {
            max.accumulateAndGet(now.incrementAndGet(), Math::max);
            try {
                Thread.sleep(5);
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            }
            now.decrementAndGet();
            return found(id);
        });

        new ParallelLookup(provider, 4, Duration.ofSeconds(10)).lookup(payments(40));

        assertThat(max.get()).isBetween(2, 4);
    }

    @Test
    void unaConsultaColgadaNoCuelgaLaConciliacion() {
        CountDownLatch never = new CountDownLatch(1);
        Provider provider = answering(id -> {
            if (id.equals("pi_0")) {
                try {
                    never.await();
                } catch (InterruptedException e) {
                    throw new IllegalStateException("interrumpida");
                }
            }
            return found(id);
        });

        List<Lookup.Looked> out = new ParallelLookup(provider, 2, Duration.ofSeconds(1)).lookup(payments(5));

        assertThat(out.get(0).found()).isNull();
        assertThat(out.stream().filter(l -> l.found() != null)).hasSize(4);
    }
}
