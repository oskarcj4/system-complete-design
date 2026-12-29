package lab.cuotas;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.concurrent.atomic.AtomicReference;
import java.util.function.Supplier;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Import;
import org.springframework.context.annotation.Primary;
import org.springframework.data.redis.connection.RedisServerCommands;
import org.springframework.data.redis.core.RedisCallback;
import org.springframework.data.redis.core.StringRedisTemplate;

/** El worker entero con un modelo falso: sin Ollama, sin descargar nada. */
@SpringBootTest(properties = {"lab.worker-enabled=false", "lab.refill-per-second=1"})
@Import({TestRedis.class, WorkerTest.Fake.class})
class WorkerTest {
  static final AtomicReference<Supplier<ModelClient.Reply>> GUION = new AtomicReference<>();

  @TestConfiguration(proxyBeanMethods = false)
  static class Fake {
    @Bean
    @Primary
    ModelClient fakeModel() {
      return (model, prompt, maxTokens) -> GUION.get().get();
    }
  }

  @Autowired GenerationWorker worker;
  @Autowired QuotaStore store;
  @Autowired Router router;
  @Autowired StringRedisTemplate redis;

  @BeforeEach
  void vaciar() {
    redis.execute((RedisCallback<Void>) c -> {
      c.serverCommands().flushAll(RedisServerCommands.FlushOption.SYNC);
      return null;
    });
  }

  private String admite() {
    var a = store.admit("ana", "hola", 256, router.route("hola", 256));
    return ((QuotaStore.Admission.Accepted) a).id();
  }

  @Test
  void generaYCobraLoReal() {
    GUION.set(() -> new ModelClient.Reply("hola", 25, 5));
    String id = admite();
    assertThat(worker.runOnce()).isTrue();
    var job = store.view(id, "ana").orElseThrow();
    assertThat(job.state()).isEqualTo("done");
    assertThat(job.charged()).isEqualTo(30);
    assertThat(store.balance("ana")).isBetween(3970L, 3972L);
  }

  @Test
  void siElModeloFallaNoCobra() {
    GUION.set(() -> {
      throw new ModelClient.ModelException("sin respuesta", null);
    });
    String id = admite();
    worker.runOnce();
    assertThat(store.view(id, "ana").orElseThrow().state()).isEqualTo("failed");
    assertThat(store.balance("ana")).isEqualTo(4000);
  }

  @Test
  void sinTrabajoNoHaceNada() {
    assertThat(worker.runOnce()).isFalse();
  }
}
