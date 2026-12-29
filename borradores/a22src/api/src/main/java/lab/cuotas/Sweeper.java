package lab.cuotas;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.dao.DataAccessException;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

@Component
@ConditionalOnProperty(name = "lab.worker-enabled", havingValue = "true")
public class Sweeper {
  private static final Logger log = LoggerFactory.getLogger(Sweeper.class);

  private final QuotaStore store;
  private final Metrics metrics;

  public Sweeper(QuotaStore store, Metrics metrics) {
    this.store = store;
    this.metrics = metrics;
  }

  @Scheduled(fixedDelay = 5_000)
  public void sweep() {
    try {
      var s = store.sweep();
      metrics.swept(s);
      if (s.died() + s.expired() + s.abandoned() > 0) {
        log.info("Barrido: {}", s);
      }
    } catch (DataAccessException e) {
      log.warn("Barrido sin Redis: {}", e.getMessage());
    }
  }
}
