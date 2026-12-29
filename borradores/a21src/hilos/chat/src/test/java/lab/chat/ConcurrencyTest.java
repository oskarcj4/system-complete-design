package lab.chat;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.Callable;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.CyclicBarrier;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import lab.chat.store.BeginResult;
import lab.chat.store.ConversationStore;
import org.junit.jupiter.api.RepeatedTest;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.Timeout;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.context.annotation.Import;

@SpringBootTest
@Import(TestcontainersConfig.class)
@Timeout(60)
class ConcurrencyTest {

    @Autowired
    ConversationStore store;

    @Test
    void diezEnviosConLaMismaClaveAbrenUnSoloTurno() throws Exception {
        UUID conversation = store.create();
        UUID key = UUID.randomUUID();

        var results = together(10, () -> store.begin(conversation, key, "hola"));

        assertThat(results).filteredOn(r -> r instanceof BeginResult.Started).hasSize(1);
        assertThat(results).filteredOn(r -> r instanceof BeginResult.Duplicate).hasSize(9);
        assertThat(store.messages(conversation)).hasSize(2);
    }

    @Test
    void diezMensajesDistintosALaVezDejanUnaSolaGeneracion() throws Exception {
        UUID conversation = store.create();

        var results = together(10, () -> store.begin(conversation, UUID.randomUUID(), "hola"));

        assertThat(results).filteredOn(r -> r instanceof BeginResult.Started).hasSize(1);
        assertThat(results).filteredOn(r -> r instanceof BeginResult.Busy).hasSize(9);
        assertThat(store.messages(conversation)).hasSize(2);
    }

    @RepeatedTest(20)
    void terminarYCancelarALaVezDejaUnSoloFinal() throws Exception {
        UUID conversation = store.create();
        var started = (BeginResult.Started) store.begin(conversation, UUID.randomUUID(), "hola");
        var barrier = new CyclicBarrier(2);

        try (ExecutorService threads = Executors.newVirtualThreadPerTaskExecutor()) {
            Future<Boolean> complete = threads.submit(() -> {
                barrier.await(5, TimeUnit.SECONDS);
                return store.finish(started.assistantId(), "complete", "respuesta entera", 10, 3);
            });
            Future<Boolean> cancel = threads.submit(() -> {
                barrier.await(5, TimeUnit.SECONDS);
                return store.finish(started.assistantId(), "cancelled", "respue", null, null);
            });
            assertThat(complete.get() ^ cancel.get()).isTrue();
        }
    }

    @Test
    void dosResumenesDesdeElMismoPuntoSoloGuardaUno() throws Exception {
        UUID conversation = store.create();

        var results = together(2, () -> store.saveSummary(conversation, "resumen", 0, 5));

        assertThat(results).containsExactlyInAnyOrder(true, false);
        assertThat(store.find(conversation).orElseThrow().summaryUpto()).isEqualTo(5);
    }

    /** N hilos que esperan la misma señal de salida. */
    private static <T> List<T> together(int n, Callable<T> task) throws Exception {
        var go = new CountDownLatch(1);
        try (ExecutorService threads = Executors.newVirtualThreadPerTaskExecutor()) {
            List<Future<T>> futures = new ArrayList<>();
            for (int i = 0; i < n; i++) {
                futures.add(threads.submit(() -> {
                    go.await();
                    return task.call();
                }));
            }
            go.countDown();
            List<T> results = new ArrayList<>();
            for (Future<T> future : futures) {
                results.add(future.get(10, TimeUnit.SECONDS));
            }
            return results;
        }
    }
}
