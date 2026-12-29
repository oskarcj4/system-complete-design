package lab.cuotas;

import io.micrometer.core.instrument.Counter;
import io.micrometer.core.instrument.Gauge;
import io.micrometer.core.instrument.MeterRegistry;
import io.micrometer.core.instrument.Timer;
import java.time.Duration;
import org.springframework.stereotype.Component;

/** Lo que Prometheus recoge. Ninguna etiqueta lleva el usuario ni el id del trabajo. */
@Component
public class Metrics {
  private final MeterRegistry registry;

  public Metrics(MeterRegistry registry, QuotaStore store) {
    this.registry = registry;
    Gauge.builder("cuotas_queue_depth", store, QuotaStore::queueSize)
        .description("Trabajos esperando turno")
        .register(registry);
  }

  public void admission(String result) {
    Counter.builder("cuotas_admissions_total").tag("result", result).register(registry).increment();
  }

  public void generation(String model, Duration took) {
    Timer.builder("cuotas_generation_seconds").tag("model", model)
        .publishPercentileHistogram().register(registry).record(took);
  }

  public void tokens(String model, int in, int out) {
    Counter.builder("cuotas_tokens_total").tag("model", model).tag("type", "input")
        .register(registry).increment(in);
    Counter.builder("cuotas_tokens_total").tag("model", model).tag("type", "output")
        .register(registry).increment(out);
  }

  /** Unidades devueltas (positivo) o cobradas de más (negativo) al reconciliar. */
  public void reconciled(long delta) {
    String direction = delta >= 0 ? "refund" : "extra";
    Counter.builder("cuotas_reconciled_units_total").tag("direction", direction)
        .register(registry).increment(Math.abs(delta));
  }

  public void swept(QuotaStore.Swept s) {
    count("died", s.died());
    count("expired", s.expired());
    count("abandoned", s.abandoned());
  }

  private void count(String kind, int n) {
    if (n > 0) {
      Counter.builder("cuotas_swept_total").tag("kind", kind).register(registry).increment(n);
    }
  }
}
