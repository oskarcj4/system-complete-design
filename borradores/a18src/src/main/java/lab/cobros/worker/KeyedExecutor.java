package lab.cobros.worker;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.Semaphore;
import java.util.function.Consumer;
import java.util.function.Function;

/**
 * Un carril por clave: dentro del carril, en orden; entre carriles, en paralelo, con un tope.
 * runAll vuelve cuando terminaron todos, así que después se puede confirmar el lote entero.
 */
public class KeyedExecutor implements AutoCloseable {

    private final ExecutorService threads = Executors.newVirtualThreadPerTaskExecutor();
    private final Semaphore permits;

    public KeyedExecutor(int maxConcurrent) {
        this.permits = new Semaphore(maxConcurrent);
    }

    public <T> void runAll(List<T> items, Function<T, String> key, Consumer<T> task) {
        Map<String, List<T>> lanes = new LinkedHashMap<>();
        for (T item : items) {
            lanes.computeIfAbsent(key.apply(item), k -> new ArrayList<>()).add(item);
        }
        List<Future<?>> running = new ArrayList<>();
        for (List<T> lane : lanes.values()) {
            running.add(threads.submit(() -> run(lane, task)));
        }
        RuntimeException failed = null;
        for (Future<?> future : running) {
            try {
                future.get();   // se esperan todos, aunque uno ya haya fallado
            } catch (ExecutionException e) {
                failed = new IllegalStateException("falló un carril", e.getCause());
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
                throw new IllegalStateException("interrumpido", e);
            }
        }
        if (failed != null) {
            throw failed;
        }
    }

    private <T> void run(List<T> lane, Consumer<T> task) {
        for (T item : lane) {
            permits.acquireUninterruptibly();
            try {
                task.accept(item);
            } finally {
                permits.release();
            }
        }
    }

    @Override
    public void close() {
        threads.close();
    }
}
