package lab.chat.gen;

import jakarta.annotation.PreDestroy;
import java.time.Duration;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Semaphore;
import java.util.concurrent.TimeUnit;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Component;

/**
 * Título y resumen en hilos virtuales. Dos límites: una sola llamada de fondo a Ollama a la vez (la otra
 * plaza de OLLAMA_NUM_PARALLEL es de la persona) y ninguna tarea repetida para la misma conversación.
 */
@Component
public class BackgroundJobs {

    private static final Logger log = LoggerFactory.getLogger(BackgroundJobs.class);

    private final Housekeeping housekeeping;
    private final ExecutorService threads = Executors.newVirtualThreadPerTaskExecutor();
    private final Semaphore model = new Semaphore(1, true);
    private final Set<String> running = ConcurrentHashMap.newKeySet();

    public BackgroundJobs(Housekeeping housekeeping) {
        this.housekeeping = housekeeping;
    }

    public void afterAnswer(UUID conversation) {
        submit("title:" + conversation, () -> housekeeping.title(conversation));
        submit("summary:" + conversation, () -> housekeeping.summarize(conversation));
    }

    /** Devuelve un futuro que se completa cuando la tarea terminó o se descartó por repetida. */
    CompletableFuture<Void> submit(String name, Runnable task) {
        if (!running.add(name)) {
            return CompletableFuture.completedFuture(null);
        }
        return CompletableFuture.runAsync(() -> {
            try {
                if (!model.tryAcquire(Duration.ofMinutes(2).toSeconds(), TimeUnit.SECONDS)) {
                    log.warn("{} descartada: Ollama ocupado demasiado tiempo", name);
                    return;
                }
                try {
                    task.run();
                } finally {
                    model.release();
                }
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            } catch (RuntimeException e) {
                log.warn("{} fallida: {}", name, e.toString());
            } finally {
                running.remove(name);
            }
        }, threads);
    }

    @PreDestroy
    void stop() {
        threads.shutdownNow();
    }
}
