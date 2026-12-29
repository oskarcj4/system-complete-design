package lab.pasarela.worker;

import java.time.LocalDate;
import java.time.ZoneOffset;

import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.context.annotation.Profile;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

/** Los relojes del worker. En las pruebas no existe (background=false): cada prueba llama runOnce(). */
@Component
@Profile("worker")
@ConditionalOnProperty(name = "pasarela.background", havingValue = "true", matchIfMissing = true)
public class Jobs {

    private final Dispatcher dispatcher;
    private final ProviderEventWorker events;
    private final Resolver resolver;
    private final Reconciler reconciler;

    public Jobs(Dispatcher dispatcher, ProviderEventWorker events, Resolver resolver, Reconciler reconciler) {
        this.dispatcher = dispatcher;
        this.events = events;
        this.resolver = resolver;
        this.reconciler = reconciler;
    }

    @Scheduled(fixedDelay = 1_000)
    void dispatch() {
        dispatcher.runOnce();
    }

    @Scheduled(fixedDelay = 1_000)
    void inbox() {
        events.runOnce();
    }

    @Scheduled(fixedDelay = 30_000)
    void resolve() {
        resolver.runOnce();
    }

    /** Cada día a las 03:30 UTC se concilia el día anterior. */
    @Scheduled(cron = "0 30 3 * * *", zone = "UTC")
    void reconcile() {
        reconciler.run(LocalDate.now(ZoneOffset.UTC).minusDays(1));
    }
}
