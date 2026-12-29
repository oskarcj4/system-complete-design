package lab.cerca.history;

import static org.assertj.core.api.Assertions.assertThat;

import java.time.Duration;
import java.time.Instant;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.CyclicBarrier;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;

import lab.cerca.AppProps;
import lab.cerca.IntegrationTest;
import lab.cerca.geo.GeoPoint;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.Timeout;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.dao.PessimisticLockingFailureException;
import org.springframework.transaction.support.TransactionTemplate;

@Timeout(60)
class ConcurrencyTest extends IntegrationTest {

    private static final Instant T0 = Instant.parse("2026-01-15T12:00:00Z");
    private static final GeoPoint HERE = new GeoPoint(4.6500, -74.0600);

    @Autowired private PositionStore store;
    @Autowired private TransactionTemplate tx;

    private static Position at(int driver, int n) {
        return new Position(driver, HERE, T0.plusMillis(n));
    }

    private ParallelBatchWriter parallel() {
        return new ParallelBatchWriter(store,
                new AppProps.History("parallel", 4, 10_000, 100, Duration.ofMillis(50), true));
    }

    @Test
    void eightThreadsOfferingAndNothingIsLost() throws Exception {
        ParallelBatchWriter writers = parallel();
        writers.start();
        CountDownLatch go = new CountDownLatch(1);
        try (var pool = Executors.newFixedThreadPool(8)) {
            List<Future<?>> futures = new ArrayList<>();
            for (int t = 0; t < 8; t++) {
                int thread = t;
                futures.add(pool.submit(() -> {
                    go.await();
                    for (int i = 0; i < 200; i++) {
                        int n = thread * 200 + i;
                        writers.offer(at(1 + n % 200, n));
                    }
                    return null;
                }));
            }
            go.countDown();
            for (Future<?> f : futures) {
                f.get(30, TimeUnit.SECONDS);
            }
        }
        writers.stop();   // vacía las cuatro colas antes de volver

        assertThat(count("driver_history")).isEqualTo(1_600);
        assertThat(writers.stats().written()).isEqualTo(1_600);
        assertThat(writers.stats().pending()).isZero();
    }

    @Test
    void theLastPositionIsTheNewestAfterParallelWrites() {
        ParallelBatchWriter writers = parallel();
        writers.start();
        for (int n = 0; n < 1_000; n++) {
            writers.offer(at(1 + n % 10, n));
        }
        writers.stop();

        var newest = jdbc.sql("SELECT recorded_at FROM driver_last WHERE driver_id = 10")
                .query(java.time.OffsetDateTime.class).single();
        assertThat(newest.toInstant()).isEqualTo(T0.plusMillis(999));
    }

    /** Dos transacciones que tocan las mismas filas en orden contrario: PostgreSQL aborta una. */
    @Test
    void oppositeOrderDeadlocks() throws Exception {
        store.write(List.of(at(1, 0), at(2, 0)));
        CyclicBarrier bothHoldOne = new CyclicBarrier(2);
        int failures = 0;
        try (var pool = Executors.newFixedThreadPool(2)) {
            Future<?> a = pool.submit(() -> lockBoth(1, 2, bothHoldOne));
            Future<?> b = pool.submit(() -> lockBoth(2, 1, bothHoldOne));
            for (Future<?> f : List.of(a, b)) {
                try {
                    f.get(30, TimeUnit.SECONDS);
                } catch (ExecutionException e) {
                    assertThat(e.getCause()).isInstanceOf(PessimisticLockingFailureException.class);
                    failures++;
                }
            }
        }
        assertThat(failures).isEqualTo(1);
    }

    /** El mismo orden, el que da latestPerDriver: una espera a la otra y las dos terminan. */
    @Test
    void sortedBatchesNeverDeadlock() throws Exception {
        CyclicBarrier start = new CyclicBarrier(2);
        try (var pool = Executors.newFixedThreadPool(2)) {
            List<Future<?>> futures = new ArrayList<>();
            for (int t = 0; t < 2; t++) {
                boolean reversed = t == 1;
                futures.add(pool.submit(() -> {
                    start.await(10, TimeUnit.SECONDS);
                    for (int round = 0; round < 50; round++) {
                        int n = round * 10 + (reversed ? 1 : 0);
                        List<Position> batch = reversed
                                ? List.of(at(2, n), at(1, n))
                                : List.of(at(1, n), at(2, n));
                        store.write(batch);
                    }
                    return null;
                }));
            }
            for (Future<?> f : futures) {
                f.get(30, TimeUnit.SECONDS);
            }
        }
        assertThat(count("driver_history")).isEqualTo(200);
    }

    private void lockBoth(int first, int second, CyclicBarrier barrier) {
        tx.executeWithoutResult(status -> {
            lock(first);
            try {
                barrier.await(10, TimeUnit.SECONDS);
            } catch (Exception e) {
                throw new IllegalStateException(e);
            }
            lock(second);
        });
    }

    private void lock(int driver) {
        jdbc.sql("UPDATE driver_last SET recorded_at = recorded_at WHERE driver_id = ?").param(driver).update();
    }
}
