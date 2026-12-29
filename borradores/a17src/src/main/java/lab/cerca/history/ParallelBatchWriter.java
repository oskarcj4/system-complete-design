package lab.cerca.history;

import java.util.List;
import java.util.stream.IntStream;

import lab.cerca.AppProps;
import org.springframework.context.SmartLifecycle;

/**
 * La versión con hilos: una partición por hilo virtual, cada una con su cola.
 * Un repartidor cae siempre en la misma, así que sus posiciones se escriben en orden
 * y dos hilos nunca bloquean la misma fila de driver_last.
 */
public class ParallelBatchWriter implements PositionWriter, SmartLifecycle {

    private final List<BatchWriter> partitions;

    ParallelBatchWriter(PositionStore store, AppProps.History h) {
        int n = h.threads();
        this.partitions = IntStream.range(0, n)
                .mapToObj(i -> new BatchWriter(store, h.capacity() / n, h.batchSize(), h.flushEvery(),
                        h.background(), Thread.ofVirtual().name("history-writer-" + i).factory()))
                .toList();
    }

    @Override
    public boolean offer(Position position) {
        return partitions.get(Math.floorMod(position.driverId(), partitions.size())).offer(position);
    }

    @Override
    public void flushNow() {
        partitions.forEach(BatchWriter::flushNow);
    }

    @Override
    public Stats stats() {
        return partitions.stream().map(BatchWriter::stats).reduce(Stats::plus).orElseThrow();
    }

    @Override
    public void start() {
        partitions.forEach(BatchWriter::start);
    }

    @Override
    public void stop() {
        // En paralelo: el apagado tarda lo que la partición más lenta, no la suma de todas.
        List<Thread> stoppers = partitions.stream()
                .map(p -> Thread.ofVirtual().start(p::stop))
                .toList();
        for (Thread t : stoppers) {
            try {
                t.join();
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
                return;
            }
        }
    }

    @Override
    public boolean isRunning() {
        return partitions.stream().anyMatch(BatchWriter::isRunning);
    }

    @Override
    public int getPhase() {
        return 0;
    }
}
