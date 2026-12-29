package lab.cobros;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import java.util.List;
import java.util.concurrent.BrokenBarrierException;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.CyclicBarrier;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.stream.IntStream;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.Timeout;

import lab.cobros.worker.KeyedExecutor;

/** Sin Kafka ni base: solo hilos. Cada prueba fuerza el orden con latches en lugar de esperar suerte. */
@Timeout(20)
class KeyedExecutorTest {

    private record Msg(String key, int seq) {
    }

    /** La falla: un hilo por mensaje. El segundo del mismo cliente termina antes que el primero. */
    @Test
    void unHiloPorMensajeRompeElOrden() throws Exception {
        List<Integer> applied = new CopyOnWriteArrayList<>();
        CountDownLatch secondDone = new CountDownLatch(1);
        try (ExecutorService pool = Executors.newVirtualThreadPerTaskExecutor()) {
            pool.submit(() -> {
                await(secondDone);
                applied.add(1);
            });
            pool.submit(() -> {
                applied.add(2);
                secondDone.countDown();
            });
        }
        assertThat(applied).containsExactly(2, 1);
    }

    @Test
    void conCarrilesElOrdenDeCadaClaveSeConserva() {
        List<Msg> batch = IntStream.range(0, 200).mapToObj(i -> new Msg("cus-" + i % 5, i)).toList();
        List<Msg> applied = new CopyOnWriteArrayList<>();
        try (KeyedExecutor executor = new KeyedExecutor(8)) {
            executor.runAll(batch, Msg::key, applied::add);
        }
        for (int k = 0; k < 5; k++) {
            String key = "cus-" + k;
            assertThat(applied.stream().filter(m -> m.key().equals(key)).map(Msg::seq).toList()).isSorted();
        }
        assertThat(applied).hasSize(200);
    }

    /** Si las dos claves no corrieran a la vez, la barrera vencería. */
    @Test
    void clavesDistintasCorrenALaVez() {
        CyclicBarrier together = new CyclicBarrier(2);
        try (KeyedExecutor executor = new KeyedExecutor(2)) {
            executor.runAll(List.of(new Msg("a", 1), new Msg("b", 1)), Msg::key, m -> meet(together));
        }
    }

    @Test
    void nuncaHayMasTareasQueElTope() {
        AtomicInteger now = new AtomicInteger();
        AtomicInteger max = new AtomicInteger();
        List<Msg> batch = IntStream.range(0, 40).mapToObj(i -> new Msg("cus-" + i, i)).toList();
        try (KeyedExecutor executor = new KeyedExecutor(4)) {
            executor.runAll(batch, Msg::key, m -> {
                max.accumulateAndGet(now.incrementAndGet(), Math::max);
                sleep(10);
                now.decrementAndGet();
            });
        }
        assertThat(max.get()).isLessThanOrEqualTo(4);
    }

    /** Un carril que falla no corta a los demás, y el que llama se entera: no confirma el lote. */
    @Test
    void siUnCarrilFallaLosDemasTerminanYSeAvisa() {
        List<Msg> applied = new CopyOnWriteArrayList<>();
        List<Msg> batch = List.of(new Msg("a", 1), new Msg("a", 2), new Msg("b", 1), new Msg("b", 2));
        try (KeyedExecutor executor = new KeyedExecutor(2)) {
            assertThatThrownBy(() -> executor.runAll(batch, Msg::key, m -> {
                if (m.equals(new Msg("a", 1))) {
                    throw new IllegalStateException("sin base");
                }
                applied.add(m);
            })).hasRootCauseMessage("sin base");
        }
        assertThat(applied).containsExactly(new Msg("b", 1), new Msg("b", 2));
    }

    private static void await(CountDownLatch latch) {
        try {
            assertThat(latch.await(5, TimeUnit.SECONDS)).isTrue();
        } catch (InterruptedException e) {
            throw new AssertionError(e);
        }
    }

    private static void meet(CyclicBarrier barrier) {
        try {
            barrier.await(5, TimeUnit.SECONDS);
        } catch (InterruptedException | BrokenBarrierException | TimeoutException e) {
            throw new AssertionError("las dos claves no corrieron a la vez", e);
        }
    }

    private static void sleep(long millis) {
        try {
            Thread.sleep(millis);
        } catch (InterruptedException e) {
            throw new AssertionError(e);
        }
    }
}
