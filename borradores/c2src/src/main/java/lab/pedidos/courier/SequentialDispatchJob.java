package lab.pedidos.courier;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.context.annotation.Profile;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

import lab.pedidos.AppProps;

/** El reparto tradicional: cada segundo, un pedido detrás de otro. */
@Component
@Profile("worker")
@ConditionalOnProperty(name = "app.dispatch.parallel", havingValue = "false", matchIfMissing = true)
public class SequentialDispatchJob {

    private static final Logger log = LoggerFactory.getLogger(SequentialDispatchJob.class);

    private final Dispatcher dispatcher;
    private final AppProps props;

    public SequentialDispatchJob(Dispatcher dispatcher, AppProps props) {
        this.dispatcher = dispatcher;
        this.props = props;
    }

    @Scheduled(fixedDelay = 1000)
    void scheduled() {
        if (props.background()) {
            run();
        }
    }

    public void run() {
        for (long orderId : dispatcher.waiting()) {
            dispatcher.assign(orderId)
                    .ifPresent(courier -> log.info("Pedido {} asignado a {}", orderId, courier));
        }
    }
}
