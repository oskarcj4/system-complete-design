package lab.chat.ws;

import java.util.concurrent.ThreadLocalRandom;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.context.SmartLifecycle;
import org.springframework.stereotype.Component;

import lab.chat.AppProps;
import lab.chat.protocol.ServerFrames;
import lab.chat.session.LocalSessions;

/**
 * El apagado. Con SIGTERM, antes de cerrar Tomcat, le pide a cada cliente que vuelva en un momento
 * distinto y espera a que se vayan. Sin esto, todas las conexiones se cortan en el mismo instante.
 */
@Component
public class Drainer implements SmartLifecycle {

    private static final Logger log = LoggerFactory.getLogger(Drainer.class);

    private final LocalSessions sessions;
    private final AppProps props;
    private volatile boolean running;

    public Drainer(LocalSessions sessions, AppProps props) {
        this.sessions = sessions;
        this.props = props;
    }

    @Override
    public void start() {
        running = true;
    }

    @Override
    public void stop() {
        running = false;
        long spread = props.drainSpread().toMillis();
        var open = sessions.all();
        log.info("apagando: {} conexiones repartidas en {} ms", open.size(), spread);
        if (open.isEmpty() || spread <= 0) {
            return;
        }
        open.forEach(s -> s.send(new ServerFrames.Reconnect(ThreadLocalRandom.current().nextLong(spread))));
        long deadline = System.nanoTime() + props.drainSpread().plusSeconds(1).toNanos();
        while (!sessions.all().isEmpty() && System.nanoTime() < deadline) {
            try {
                Thread.sleep(100);
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
                return;
            }
        }
    }

    @Override
    public boolean isRunning() {
        return running;
    }

    /** La fase más alta se detiene primero: antes que el servidor web. */
    @Override
    public int getPhase() {
        return Integer.MAX_VALUE;
    }
}
