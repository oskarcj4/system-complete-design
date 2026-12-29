package lab.pedidos.courier;

import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.Semaphore;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.context.annotation.Profile;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

import lab.pedidos.AppProps;

/**
 * El mismo reparto, con un hilo virtual por pedido. El Semaphore limita cuántos tocan la base a la vez:
 * hilos virtuales hay de sobra, conexiones no. Quién gana cada repartidor lo sigue decidiendo PostgreSQL.
 */
@Component
@Profile("worker")
@ConditionalOnProperty(name = "app.dispatch.parallel", havingValue = "true")
public class ParallelDispatchJob {

    private static final Logger log = LoggerFactory.getLogger(ParallelDispatchJob.class);

    private final Dispatcher dispatcher;
    private final AppProps props;

    public ParallelDispatchJob(Dispatcher dispatcher, AppProps props) {
        this.dispatcher = dispatcher;
        this.props = props;
    }

    @Scheduled(fixedDelay = 1000)
    void scheduled() throws InterruptedException {
        if (props.background()) {
            run();
        }
    }

    public void run() throws InterruptedException {
        Semaphore permits = new Semaphore(props.dispatch().maxConcurrent());
        List<Future<?>> tasks = new ArrayList<>();
        // close() espera a que terminen todas las tareas: la ronda siguiente no se monta sobre esta.
        try (ExecutorService pool = Executors.newVirtualThreadPerTaskExecutor()) {
            for (long orderId : dispatcher.waiting()) {
                tasks.add(pool.submit(() -> {
                    permits.acquire();
                    try {
                        dispatcher.assign(orderId)
                                .ifPresent(courier -> log.info("Pedido {} asignado a {}", orderId, courier));
                    } finally {
                        permits.release();
                    }
                    return null;
                }));
            }
        }
        // Un fallo dentro de un hilo se queda en su Future: hay que sacarlo, o se pierde en silencio.
        for (Future<?> task : tasks) {
            try {
                task.get();
            } catch (ExecutionException e) {
                log.warn("Un pedido no se pudo repartir; se intenta en la ronda siguiente", e.getCause());
            }
        }
    }
}
