package lab.chat.gen;

import jakarta.annotation.PreDestroy;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Component;

/** Lo que puede esperar: el título y el resumen. Un solo hilo, en orden de llegada. */
@Component
public class BackgroundJobs {

    private static final Logger log = LoggerFactory.getLogger(BackgroundJobs.class);

    private final Housekeeping housekeeping;
    private final ExecutorService queue = Executors.newSingleThreadExecutor();

    public BackgroundJobs(Housekeeping housekeeping) {
        this.housekeeping = housekeeping;
    }

    public void afterAnswer(UUID conversation) {
        for (Runnable task : List.<Runnable>of(
                () -> housekeeping.title(conversation),
                () -> housekeeping.summarize(conversation))) {
            queue.submit(() -> {
                try {
                    task.run();
                } catch (RuntimeException e) {
                    log.warn("Tarea de fondo fallida en {}: {}", conversation, e.toString());
                }
            });
        }
    }

    @PreDestroy
    void stop() {
        queue.shutdownNow();
    }
}
