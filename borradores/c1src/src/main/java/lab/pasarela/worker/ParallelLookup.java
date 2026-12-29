package lab.pasarela.worker;

import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.Semaphore;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;

import lab.pasarela.payment.Payment;
import lab.pasarela.provider.Provider;

/**
 * La versión con hilos: por lotes, con un hilo virtual por consulta y un Semaphore que limita cuántas van a la
 * vez (Stripe limita las requests por segundo). Los hilos solo preguntan; escribir en la base lo sigue haciendo
 * un solo hilo.
 */
public class ParallelLookup implements Lookup {

    private static final int BATCH = 100;

    private final Provider provider;
    private final Semaphore permits;
    private final Duration batchTimeout;

    public ParallelLookup(Provider provider, int parallelism, Duration batchTimeout) {
        this.provider = provider;
        this.permits = new Semaphore(parallelism);
        this.batchTimeout = batchTimeout;
    }

    @Override
    public List<Looked> lookup(List<Payment> payments) {
        List<Looked> out = new ArrayList<>(payments.size());
        try (var executor = Executors.newVirtualThreadPerTaskExecutor()) {
            for (int from = 0; from < payments.size(); from += BATCH) {
                List<Payment> batch = payments.subList(from, Math.min(from + BATCH, payments.size()));
                lookupBatch(executor, batch, out);
            }
        }
        return out;
    }

    private void lookupBatch(ExecutorService executor, List<Payment> batch, List<Looked> out) {
        List<Future<Looked>> futures = new ArrayList<>(batch.size());
        for (Payment p : batch) {
            futures.add(executor.submit(() -> one(p)));
        }
        long deadline = System.nanoTime() + batchTimeout.toNanos();
        for (int i = 0; i < futures.size(); i++) {
            try {
                out.add(futures.get(i).get(Math.max(0, deadline - System.nanoTime()), TimeUnit.NANOSECONDS));
            } catch (TimeoutException e) {
                futures.get(i).cancel(true);
                out.add(new Looked(batch.get(i), null, "sin respuesta antes del plazo"));
            } catch (ExecutionException e) {
                out.add(new Looked(batch.get(i), null, String.valueOf(e.getCause().getMessage())));
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
                throw new IllegalStateException("Conciliación interrumpida", e);
            }
        }
    }

    private Looked one(Payment p) throws InterruptedException {
        permits.acquire();
        try {
            return new Looked(p, provider.retrieve(p.providerId()), null);
        } finally {
            permits.release();
        }
    }
}
