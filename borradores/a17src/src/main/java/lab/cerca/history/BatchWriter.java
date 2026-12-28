package lab.cerca.history;

import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.ArrayBlockingQueue;
import java.util.concurrent.BlockingQueue;
import java.util.concurrent.ThreadFactory;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.atomic.AtomicLong;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.context.SmartLifecycle;
import org.springframework.dao.DataIntegrityViolationException;

/** Junta posiciones y las escribe de a lotes, con un solo hilo. */
public class BatchWriter implements PositionWriter, SmartLifecycle {

    private static final Logger log = LoggerFactory.getLogger(BatchWriter.class);
    private static final int ATTEMPTS_WHEN_STOPPING = 3;

    private final PositionStore store;
    private final BlockingQueue<Position> queue;
    private final int batchSize;
    private final Duration flushEvery;
    private final boolean background;
    private final ThreadFactory threads;

    private final AtomicLong accepted = new AtomicLong();
    private final AtomicLong written = new AtomicLong();
    private final AtomicLong rejected = new AtomicLong();
    private final AtomicLong discarded = new AtomicLong();
    private final AtomicLong failedBatches = new AtomicLong();
    private final AtomicInteger inFlight = new AtomicInteger();

    private volatile boolean running;
    private Thread thread;

    BatchWriter(PositionStore store, int capacity, int batchSize, Duration flushEvery,
                boolean background, ThreadFactory threads) {
        this.store = store;
        this.queue = new ArrayBlockingQueue<>(capacity);
        this.batchSize = batchSize;
        this.flushEvery = flushEvery;
        this.background = background;
        this.threads = threads;
    }

    @Override
    public boolean offer(Position position) {
        // offer, no put: con la base caída, el PUT no se puede quedar esperando lugar.
        if (queue.offer(position)) {
            accepted.incrementAndGet();
            return true;
        }
        rejected.incrementAndGet();
        return false;
    }

    @Override
    public void flushNow() {
        List<Position> batch = new ArrayList<>(batchSize);
        while (queue.drainTo(batch, batchSize) > 0) {
            writeWithRetry(batch);
            batch.clear();
        }
    }

    @Override
    public Stats stats() {
        return new Stats(accepted.get(), written.get(), rejected.get(), discarded.get(),
                failedBatches.get(), queue.size() + inFlight.get());
    }

    @Override
    public void start() {
        running = true;
        if (background) {
            thread = threads.newThread(this::loop);
            thread.start();
        }
    }

    @Override
    public void stop() {
        running = false;
        if (thread != null) {
            try {
                // Sin interrupt: cortar un commit a la mitad deja la duda de si se hizo.
                thread.join(Duration.ofSeconds(20));
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            }
        }
    }

    @Override
    public boolean isRunning() {
        return running;
    }

    /** Fase baja: se detiene después del servidor web, cuando ya no entran posiciones. */
    @Override
    public int getPhase() {
        return 0;
    }

    private void loop() {
        try {
            while (running) {
                List<Position> batch = nextBatch();
                if (!batch.isEmpty()) {
                    writeWithRetry(batch);
                }
            }
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
        flushNow();
    }

    /** Espera la primera y junta hasta batchSize o hasta que pase flushEvery. */
    private List<Position> nextBatch() throws InterruptedException {
        List<Position> batch = new ArrayList<>(batchSize);
        long deadline = System.nanoTime() + flushEvery.toNanos();
        while (batch.size() < batchSize && running) {
            long left = deadline - System.nanoTime();
            if (left <= 0) {
                break;
            }
            // De a 100 ms como mucho, para que stop() no espere un flushEvery entero.
            Position p = queue.poll(Math.min(left, TimeUnit.MILLISECONDS.toNanos(100)), TimeUnit.NANOSECONDS);
            if (p != null) {
                batch.add(p);
                queue.drainTo(batch, batchSize - batch.size());
                inFlight.set(batch.size());   // ya salieron de la cola: siguen pendientes
            }
        }
        return batch;
    }

    private void writeWithRetry(List<Position> batch) {
        inFlight.set(batch.size());
        long backoff = 100;
        int attempt = 0;
        try {
            while (true) {
                try {
                    store.write(batch);
                    written.addAndGet(batch.size());
                    return;
                } catch (DataIntegrityViolationException e) {
                    // Una fila mala tumba el lote entero y lo haría para siempre.
                    writeOneByOne(batch);
                    return;
                } catch (RuntimeException e) {
                    failedBatches.incrementAndGet();
                    log.warn("lote de {} sin escribir: {}", batch.size(), e.getMessage());
                    if (!running && ++attempt >= ATTEMPTS_WHEN_STOPPING) {
                        discarded.addAndGet(batch.size());
                        log.error("se pierden {} posiciones: la base no contesta al apagar", batch.size());
                        return;
                    }
                    pause(backoff);
                    backoff = Math.min(backoff * 2, 5_000);
                }
            }
        } finally {
            inFlight.set(0);
        }
    }

    private void writeOneByOne(List<Position> batch) {
        for (Position p : batch) {
            try {
                store.write(List.of(p));
                written.incrementAndGet();
            } catch (DataIntegrityViolationException e) {
                discarded.incrementAndGet();
                log.warn("posición descartada, repartidor {}: {}", p.driverId(), e.getMostSpecificCause().getMessage());
            } catch (RuntimeException e) {
                failedBatches.incrementAndGet();
                discarded.incrementAndGet();
                log.warn("posición perdida al escribir de a una: {}", e.getMessage());
            }
        }
    }

    private static void pause(long millis) {
        try {
            Thread.sleep(millis);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
    }
}
