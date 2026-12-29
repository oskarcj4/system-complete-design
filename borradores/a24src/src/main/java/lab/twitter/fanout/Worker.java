package lab.twitter.fanout;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.attribute.FileTime;
import java.time.Instant;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.context.SmartLifecycle;
import org.springframework.context.annotation.Profile;
import org.springframework.stereotype.Component;

import lab.twitter.AppProps;

/** El hilo del worker: publica lo de la outbox, rescata lo colgado y reparte lo nuevo. */
@Component
@Profile("worker")
public class Worker implements SmartLifecycle {

    private static final Logger log = LoggerFactory.getLogger(Worker.class);
    private static final Path ALIVE = Path.of("/tmp/alive");

    private final OutboxRelay relay;
    private final FanoutConsumer consumer;
    private final boolean background;

    private volatile boolean running;
    private Thread thread;

    public Worker(OutboxRelay relay, FanoutConsumer consumer, AppProps props) {
        this.relay = relay;
        this.consumer = consumer;
        this.background = props.background();
    }

    private void loop() {
        // Al arrancar y después de un error: si Redis perdió sus datos, el grupo ya no está.
        boolean needGroup = true;
        while (running) {
            try {
                beat();
                if (needGroup) {
                    consumer.ensureGroup();
                    needGroup = false;
                }
                relay.relayOnce();
                consumer.reapOnce();
                consumer.pollOnce();
            } catch (RuntimeException e) {
                needGroup = true;
                log.warn("Vuelta fallida ({}); pruebo en 1 s", e.getMessage());
                try {
                    Thread.sleep(1000);
                } catch (InterruptedException interrupted) {
                    return;
                }
            }
        }
    }

    // Lo que mira el healthcheck de compose.
    private void beat() {
        try {
            if (Files.notExists(ALIVE)) {
                Files.createFile(ALIVE);
            }
            Files.setLastModifiedTime(ALIVE, FileTime.from(Instant.now()));
        } catch (IOException e) {
            log.debug("No pude tocar {}: {}", ALIVE, e.getMessage());
        }
    }

    @Override
    public void start() {
        running = true;
        thread = Thread.ofPlatform().name("fanout").start(this::loop);
    }

    @Override
    public void stop() {
        running = false;
        try {
            thread.join(10_000);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
    }

    @Override
    public boolean isRunning() {
        return running;
    }

    @Override
    public boolean isAutoStartup() {
        return background;
    }
}
