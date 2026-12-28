package lab.cuotas;

import java.time.Duration;
import java.util.UUID;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.TimeUnit;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.context.SmartLifecycle;
import org.springframework.dao.DataAccessException;
import org.springframework.stereotype.Component;

/** Un solo hilo que toma el turno, genera y reconcilia. El "de a uno" lo garantiza Redis. */
@Component
public class GenerationWorker implements SmartLifecycle {
  private static final Logger log = LoggerFactory.getLogger(GenerationWorker.class);

  private final QuotaStore store;
  private final ModelClient model;
  private final Metrics metrics;
  private final Props props;
  private final String owner = UUID.randomUUID().toString();
  private final ScheduledExecutorService renewer =
      Executors.newSingleThreadScheduledExecutor(Thread.ofPlatform().name("lease").factory());
  private volatile boolean running;
  private Thread thread;

  public GenerationWorker(QuotaStore store, ModelClient model, Metrics metrics, Props props) {
    this.store = store;
    this.model = model;
    this.metrics = metrics;
    this.props = props;
  }

  @Override
  public void start() {
    if (!props.workerEnabled()) {
      return;
    }
    running = true;
    thread = Thread.ofVirtual().name("worker").start(this::loop);
  }

  @Override
  public void stop() {
    running = false;
    if (thread != null) {
      thread.interrupt();
    }
    renewer.shutdownNow();
  }

  @Override
  public boolean isRunning() {
    return running;
  }

  private void loop() {
    while (running) {
      try {
        if (!runOnce()) {
          Thread.sleep(200);
        }
      } catch (InterruptedException e) {
        return;
      } catch (DataAccessException e) {
        log.warn("Redis no responde: {}", e.getMessage());
        pause(Duration.ofSeconds(2));
      } catch (RuntimeException e) {
        log.error("Fallo en el worker", e);
        pause(Duration.ofSeconds(1));
      }
    }
  }

  /**
   * Atiende un trabajo si hay turno y cola. Lo usan el bucle y las pruebas.
   * synchronized: un owner es un solo hilo, porque take devuelve otra vez su propio trabajo.
   */
  public synchronized boolean runOnce() {
    var next = store.take(owner);
    if (next.isEmpty()) {
      return false;
    }
    generate(next.get());
    return true;
  }

  private void generate(QuotaStore.Job job) {
    long every = props.lease().toMillis() / 3;
    var renewal = renewer.scheduleAtFixedRate(() -> renew(job.id()), every, every,
        TimeUnit.MILLISECONDS);
    long start = System.nanoTime();
    try {
      ModelClient.Reply r = model.generate(job.model(), job.prompt(), job.maxTokens());
      long actual = (long) (r.inputTokens() + r.outputTokens()) * job.weight();
      metrics.generation(job.model(), Duration.ofNanos(System.nanoTime() - start));
      metrics.tokens(job.model(), r.inputTokens(), r.outputTokens());
      settle(job, "done", actual, r.text(), r.inputTokens(), r.outputTokens());
    } catch (RuntimeException e) {
      // Cualquier fallo, no solo el de Ollama: sin respuesta no se cobra.
      log.warn("La generación {} falló: {}", job.id(), e.toString());
      settle(job, "failed", 0, "", 0, 0);
    } finally {
      renewal.cancel(false);
    }
  }

  private void renew(String id) {
    try {
      if (!store.renew(id, owner)) {
        log.warn("El lease de {} ya no es mío", id);
      }
    } catch (DataAccessException e) {
      log.warn("No pude renovar el lease de {}: {}", id, e.getMessage());
    }
  }

  private void settle(QuotaStore.Job job, String state, long actual, String answer, int in, int out) {
    for (int attempt = 1; ; attempt++) {
      try {
        if (store.settle(job.id(), owner, state, actual, answer, in, out)) {
          metrics.reconciled(job.cost() - actual);
        } else {
          log.warn("La reserva de {} ya estaba cerrada", job.id());
        }
        return;
      } catch (DataAccessException e) {
        if (attempt == 5) {
          log.error("No pude reconciliar {}: lo cerrará el barrido", job.id());
          return;
        }
        pause(Duration.ofSeconds(attempt));
      }
    }
  }

  private static void pause(Duration d) {
    try {
      Thread.sleep(d);
    } catch (InterruptedException e) {
      Thread.currentThread().interrupt();
    }
  }
}
