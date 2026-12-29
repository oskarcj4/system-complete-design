package lab.twitter.counters;

import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.context.annotation.Profile;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

/** Los relojes del worker. En las pruebas no existe: cada una llama a mano. */
@Component
@Profile("worker")
@ConditionalOnProperty(name = "app.background", havingValue = "true")
public class CounterSchedule {

    private final CounterFlusher flusher;

    public CounterSchedule(CounterFlusher flusher) {
        this.flusher = flusher;
    }

    @Scheduled(fixedDelayString = "${app.counters.flush-every-ms}")
    void flush() {
        flusher.flushOnce();
    }

    @Scheduled(fixedDelayString = "${app.counters.reconcile-every-ms}",
            initialDelayString = "${app.counters.reconcile-every-ms}")
    void reconcile() {
        flusher.reconcileOnce();
    }
}
