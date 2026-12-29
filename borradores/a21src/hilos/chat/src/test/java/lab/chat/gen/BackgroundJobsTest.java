package lab.chat.gen;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicInteger;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.Timeout;

@Timeout(30)
class BackgroundJobsTest {

    private final BackgroundJobs jobs = new BackgroundJobs(null);

    @Test
    void nuncaHayDosLlamadasDeFondoALaVez() throws Exception {
        var inside = new AtomicInteger();
        var most = new AtomicInteger();
        List<CompletableFuture<Void>> all = new ArrayList<>();
        for (int i = 0; i < 20; i++) {
            all.add(jobs.submit("tarea-" + i, () -> {
                most.accumulateAndGet(inside.incrementAndGet(), Math::max);
                Thread.onSpinWait();
                inside.decrementAndGet();
            }));
        }
        CompletableFuture.allOf(all.toArray(CompletableFuture[]::new)).get(10, TimeUnit.SECONDS);

        assertThat(most.get()).isEqualTo(1);
    }

    @Test
    void laMismaTareaNoSeEncolaDosVeces() throws Exception {
        var started = new CountDownLatch(1);
        var release = new CountDownLatch(1);
        var runs = new AtomicInteger();
        Runnable task = () -> {
            runs.incrementAndGet();
            started.countDown();
            try {
                release.await(5, TimeUnit.SECONDS);
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            }
        };
        var first = jobs.submit("summary:1", task);
        assertThat(started.await(5, TimeUnit.SECONDS)).isTrue();
        var second = jobs.submit("summary:1", task);
        assertThat(second).isDone();
        release.countDown();
        first.get(5, TimeUnit.SECONDS);

        assertThat(runs.get()).isEqualTo(1);
    }
}
