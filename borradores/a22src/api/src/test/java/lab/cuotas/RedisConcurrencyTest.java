package lab.cuotas;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CyclicBarrier;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import java.util.function.IntFunction;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.context.annotation.Import;
import org.springframework.data.redis.connection.RedisServerCommands;
import org.springframework.data.redis.core.RedisCallback;
import org.springframework.data.redis.core.StringRedisTemplate;

/** Los mismos cruces contra los scripts Lua: aquí no hace falta ningún lock en Java. */
@SpringBootTest(properties = {"lab.worker-enabled=false", "lab.refill-per-second=1"})
@Import(TestRedis.class)
class RedisConcurrencyTest {
  private static final List<String> DIEZ = List.of("ana", "beto", "carla", "dario", "elena",
      "fabio", "gina", "hugo", "ines", "juan");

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

  private static <T> List<T> aLaVez(IntFunction<T> accion) throws Exception {
    var salida = new CyclicBarrier(10);
    try (var pool = Executors.newVirtualThreadPerTaskExecutor()) {
      var tareas = new ArrayList<Future<T>>();
      for (int i = 0; i < 10; i++) {
        int n = i;
        tareas.add(pool.submit(() -> {
          salida.await(5, TimeUnit.SECONDS);
          return accion.apply(n);
        }));
      }
      var out = new ArrayList<T>();
      for (var t : tareas) {
        out.add(t.get(10, TimeUnit.SECONDS));
      }
      return out;
    }
  }

  private QuotaStore.Admission pide(String user) {
    return store.admit(user, "hola", 256, router.route("hola", 256));
  }

  @Test
  void diezPeticionesDeAnaCobranUnaSola() throws Exception {
    var r = aLaVez(i -> pide("ana"));
    assertThat(r).filteredOn(a -> a instanceof QuotaStore.Admission.Accepted).hasSize(1);
    assertThat(store.balance("ana")).isBetween(3723L, 3725L);
  }

  @Test
  void diezPersonasRecibenDiezPosicionesDistintas() throws Exception {
    var posiciones = aLaVez(i -> ((QuotaStore.Admission.Accepted) pide(DIEZ.get(i))).position());
    assertThat(posiciones).containsExactlyInAnyOrder(1, 2, 3, 4, 5, 6, 7, 8, 9, 10);
  }

  @Test
  void diezWorkersYUnSoloTurno() throws Exception {
    DIEZ.forEach(this::pide);
    var tomados = aLaVez(i -> store.take("w" + i).isPresent());
    assertThat(tomados).filteredOn(t -> t).hasSize(1);
  }

  @Test
  void diezLiquidacionesDeLaMismaReservaCobranUna() throws Exception {
    String id = ((QuotaStore.Admission.Accepted) pide("ana")).id();
    store.take("w1");
    var r = aLaVez(i -> store.settle(id, "w1", "done", 40, "ok", 20, 20));
    assertThat(r).filteredOn(ok -> ok).hasSize(1);
    assertThat(store.balance("ana")).isBetween(3960L, 3962L);
  }
}
