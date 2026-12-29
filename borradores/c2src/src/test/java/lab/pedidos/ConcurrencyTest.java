package lab.pedidos;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.Callable;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.CyclicBarrier;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.Timeout;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.dao.PessimisticLockingFailureException;
import org.springframework.transaction.support.TransactionTemplate;

import lab.pedidos.courier.Dispatcher;
import lab.pedidos.courier.ParallelDispatchJob;

/** Cada prueba pone varios hilos a la vez en el punto que se rompe. El Timeout corta un bloqueo sin fin. */
@Timeout(30)
class ConcurrencyTest extends IntegrationTest {

    @Autowired
    private Dispatcher dispatcher;
    @Autowired
    private TransactionTemplate tx;
    @Autowired
    private AppProps props;

    /** Lanza todas las tareas y devuelve sus resultados; la excepción de una tarea hace fallar la prueba. */
    private static <T> List<T> together(List<Callable<T>> tasks) throws Exception {
        CountDownLatch start = new CountDownLatch(1);
        try (ExecutorService pool = Executors.newVirtualThreadPerTaskExecutor()) {
            List<Future<T>> futures = new ArrayList<>();
            for (Callable<T> task : tasks) {
                futures.add(pool.submit(() -> {
                    start.await();
                    return task.call();
                }));
            }
            start.countDown();
            List<T> results = new ArrayList<>();
            for (Future<T> f : futures) {
                results.add(f.get(20, TimeUnit.SECONDS));
            }
            return results;
        }
    }

    @Test
    void readingAndThenWritingGivesOneCourierToTwoOrders() throws Exception {
        courier("carlos", 1);
        long first = paidOrder("ana");
        long second = paidOrder("beto");
        CyclicBarrier bothRead = new CyclicBarrier(2);

        // La versión ingenua: mira si está libre y después lo toma, sin condición en el UPDATE.
        Callable<Boolean> naive1 = () -> naive(first, bothRead);
        Callable<Boolean> naive2 = () -> naive(second, bothRead);
        List<Boolean> believed = together(List.of(naive1, naive2));

        // Los dos creen tener a carlos. Uno de los dos pedidos se quedó sin nadie y no lo sabe.
        assertThat(believed).containsExactly(true, true);
    }

    private boolean naive(long orderId, CyclicBarrier bothRead) throws Exception {
        boolean free = count("SELECT count(*) FROM couriers WHERE id = 'carlos' AND order_id IS NULL") == 1;
        bothRead.await(10, TimeUnit.SECONDS);
        if (free) {
            jdbc.sql("UPDATE couriers SET order_id = :o WHERE id = 'carlos'").param("o", orderId).update();
        }
        return free;
    }

    @Test
    void theConditionalUpdateGivesEachCourierToOneOrder() throws Exception {
        for (int i = 0; i < 5; i++) {
            courier("r" + i, i);
        }
        List<Callable<String>> tasks = new ArrayList<>();
        for (int i = 0; i < 20; i++) {
            long id = paidOrder("ana");
            tasks.add(() -> dispatcher.assign(id).orElse("nadie"));
        }

        List<String> winners = together(tasks).stream().filter(c -> !c.equals("nadie")).toList();

        assertThat(winners).hasSize(5).doesNotHaveDuplicates();
        assertThat(count("SELECT count(*) FROM orders WHERE status = 'ASSIGNED'")).isEqualTo(5);
    }

    @Test
    void theParallelRoundAssignsTheSameAsTheSequentialOne() throws Exception {
        for (int i = 0; i < 3; i++) {
            courier("r" + i, i);
        }
        for (int i = 0; i < 8; i++) {
            paidOrder("ana");
        }

        new ParallelDispatchJob(dispatcher, props).run();

        assertThat(count("SELECT count(*) FROM orders WHERE status = 'ASSIGNED'")).isEqualTo(3);
        assertThat(count("SELECT count(DISTINCT courier_id) FROM orders")).isEqualTo(3);
    }

    @Test
    void tenRequestsWithOneKeyChargeOnce() throws Exception {
        long id = newOrder("ana");
        List<Callable<String>> tasks = new ArrayList<>();
        for (int i = 0; i < 10; i++) {
            tasks.add(() -> payments.pay(id, "ana", "clave-1", "tok_ok").id().toString());
        }

        assertThat(together(tasks).stream().distinct()).hasSize(1);
        assertThat(count("SELECT count(*) FROM provider_charges")).isEqualTo(1);
        assertThat(count("SELECT count(*) FROM outbox WHERE type = 'order.paid'")).isEqualTo(1);
    }

    /** Por qué el reparto toma un solo repartidor por transacción, y todos los prueban en el mismo orden. */
    @Test
    void takingTwoCouriersInOppositeOrderDeadlocks() throws Exception {
        CyclicBarrier eachHoldsOne = new CyclicBarrier(2);
        Callable<String> ab = () -> lockBoth("carlos", "diana", eachHoldsOne);
        Callable<String> ba = () -> lockBoth("diana", "carlos", eachHoldsOne);

        // PostgreSQL detecta el ciclo (deadlock_timeout, 1 s) y aborta a uno de los dos.
        assertThat(together(List.of(ab, ba))).containsExactlyInAnyOrder("ok", "abortado");
    }

    private String lockBoth(String first, String second, CyclicBarrier barrier) {
        try {
            tx.executeWithoutResult(s -> {
                lock(first);
                try {
                    barrier.await(10, TimeUnit.SECONDS);
                } catch (InterruptedException | java.util.concurrent.BrokenBarrierException
                         | java.util.concurrent.TimeoutException e) {
                    throw new IllegalStateException(e);
                }
                lock(second);
            });
            return "ok";
        } catch (PessimisticLockingFailureException deadlock) {
            return "abortado";
        }
    }

    private void lock(String courier) {
        jdbc.sql("UPDATE couriers SET available = true WHERE id = :id").param("id", courier).update();
    }
}
