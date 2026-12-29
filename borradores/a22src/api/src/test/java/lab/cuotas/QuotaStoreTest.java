package lab.cuotas;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.Map;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.context.annotation.Import;
import org.springframework.data.redis.connection.RedisServerCommands;
import org.springframework.data.redis.core.RedisCallback;
import org.springframework.data.redis.core.StringRedisTemplate;

/** Sin worker ni barrido: cada prueba los llama a mano. Plazos cortos para no esperar. */
@SpringBootTest(properties = {
    "lab.worker-enabled=false", "lab.lease=400ms", "lab.heartbeat=400ms",
    "lab.refill-per-second=1", "lab.max-queue=2"})
@Import(TestRedis.class)
class QuotaStoreTest {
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

  private QuotaStore.Admission pide(String user) {
    return store.admit(user, "hola", 256, router.route("hola", 256));
  }

  private String admite(String user) {
    return ((QuotaStore.Admission.Accepted) pide(user)).id();
  }

  @Test
  void admitirCobraLaReserva() {
    var a = (QuotaStore.Admission.Accepted) pide("ana");
    assertThat(a.reserved()).isEqualTo(277);
    assertThat(a.position()).isEqualTo(1);
    assertThat(store.balance("ana")).isBetween(3723L, 3725L);
  }

  @Test
  void sinCuotaDiceCuantoEsperar() {
    long ahora = redis.execute((RedisCallback<Long>) c -> c.serverCommands().time());
    redis.opsForHash().putAll("quota:ana", Map.of("tokens", "100", "ts", Long.toString(ahora)));
    var r = (QuotaStore.Admission.Rejected) pide("ana");
    assertThat(r.reason()).isEqualTo(QuotaStore.Reason.NO_QUOTA);
    // (277 - 100) unidades a 1 por segundo
    assertThat(r.detail()).isBetween(175L, 177L);
  }

  @Test
  void unaPeticionPorPersona() {
    pide("ana");
    var r = (QuotaStore.Admission.Rejected) pide("ana");
    assertThat(r.reason()).isEqualTo(QuotaStore.Reason.BUSY);
  }

  @Test
  void laColaTieneTope() {
    pide("ana");
    pide("beto");
    var r = (QuotaStore.Admission.Rejected) pide("carla");
    assertThat(r.reason()).isEqualTo(QuotaStore.Reason.QUEUE_FULL);
    assertThat(r.detail()).isEqualTo(15);
    assertThat(store.balance("carla")).isEqualTo(4000);
  }

  @Test
  void liquidarDevuelveLaDiferenciaUnaSolaVez() {
    String id = admite("ana");
    assertThat(store.take("w1")).isPresent();
    assertThat(store.settle(id, "w1", "done", 40, "ok", 20, 20)).isTrue();
    long saldo = store.balance("ana");
    assertThat(saldo).isBetween(3960L, 3962L);
    assertThat(store.settle(id, "w1", "done", 40, "ok", 20, 20)).isFalse();
    assertThat(store.balance("ana")).isBetween(saldo, saldo + 1);
  }

  @Test
  void siCuestaMasQueLoReservadoQuedaEnDeuda() {
    String id = admite("ana");
    store.take("w1");
    store.settle(id, "w1", "done", 5000, "largo", 4744, 256);
    assertThat(store.balance("ana")).isBetween(-1000L, -998L);
    assertThat(((QuotaStore.Admission.Rejected) pide("ana")).reason())
        .isEqualTo(QuotaStore.Reason.NO_QUOTA);
  }

  @Test
  void abandonarEnLaColaDevuelveTodo() throws InterruptedException {
    String id = admite("ana");
    Thread.sleep(600);
    assertThat(store.sweep().abandoned()).isEqualTo(1);
    assertThat(store.view(id, "ana").orElseThrow().state()).isEqualTo("abandoned");
    assertThat(store.balance("ana")).isEqualTo(4000);
  }

  @Test
  void elTurnoNoSeDaAUnTrabajoAbandonado() throws InterruptedException {
    admite("ana");
    Thread.sleep(600);
    String beto = admite("beto");
    assertThat(store.take("w1").orElseThrow().id()).isEqualTo(beto);
    assertThat(store.balance("ana")).isEqualTo(4000);
  }

  @Test
  void siElWorkerMuereNoSeDevuelve() throws InterruptedException {
    String id = admite("ana");
    store.take("w1");
    Thread.sleep(600);
    assertThat(store.sweep().died()).isEqualTo(1);
    var job = store.view(id, "ana").orElseThrow();
    assertThat(job.state()).isEqualTo("failed");
    assertThat(job.charged()).isEqualTo(277);
    // Si el worker lento vuelve, ya no puede cobrar otra vez.
    assertThat(store.settle(id, "w1", "done", 40, "tarde", 20, 20)).isFalse();
    assertThat(store.balance("ana")).isBetween(3723L, 3726L);
  }

  @Test
  void renovarAlargaElPlazo() throws InterruptedException {
    String id = admite("ana");
    store.take("w1");
    for (int i = 0; i < 4; i++) {
      Thread.sleep(200);
      assertThat(store.renew(id, "w1")).isTrue();
    }
    assertThat(store.sweep().died()).isZero();
    assertThat(store.renew(id, "otro")).isFalse();
  }

  @Test
  void unaRespuestaPerdidaDeTakeSeRecupera() {
    String id = admite("ana");
    assertThat(store.take("w1").orElseThrow().id()).isEqualTo(id);
    assertThat(store.take("w1").orElseThrow().id()).isEqualTo(id);
    assertThat(store.take("w2")).isEmpty();
  }

  @Test
  void soloSeCancelaLoQueEsperaYEsTuyo() {
    String ana = admite("ana");
    String beto = admite("beto");
    store.take("w1");
    assertThat(store.cancel(ana, "ana")).isEqualTo(QuotaStore.CancelResult.NOT_QUEUED);
    assertThat(store.cancel(beto, "ana")).isEqualTo(QuotaStore.CancelResult.NOT_FOUND);
    assertThat(store.cancel(beto, "beto")).isEqualTo(QuotaStore.CancelResult.OK);
    assertThat(store.balance("beto")).isEqualTo(4000);
  }
}
