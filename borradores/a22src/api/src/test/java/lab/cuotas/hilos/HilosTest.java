package lab.cuotas.hilos;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.CyclicBarrier;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;
import java.util.concurrent.atomic.AtomicInteger;
import org.junit.jupiter.api.Test;

/** Java puro: ni Spring ni Docker. */
class HilosTest {

  /** 10 hilos cobran 1000 de un saldo de 4000. Cuántos lo consiguen. */
  private static int diezCobran(Balance balance) throws Exception {
    var ok = new AtomicInteger();
    try (var pool = Executors.newVirtualThreadPerTaskExecutor()) {
      var tareas = new ArrayList<Future<?>>();
      for (int i = 0; i < 10; i++) {
        tareas.add(pool.submit(() -> {
          if (balance.reserve(1000)) {
            ok.incrementAndGet();
          }
        }));
      }
      for (var t : tareas) {
        t.get(5, TimeUnit.SECONDS);
      }
    }
    return ok.get();
  }

  @Test
  void leerYDespuesEscribirVendeDeMas() throws Exception {
    var cruce = new CyclicBarrier(10);
    var balance = new NaiveBalance(4000, () -> {
      try {
        cruce.await(5, TimeUnit.SECONDS); // los diez ya leyeron 4000
      } catch (Exception e) {
        throw new IllegalStateException(e);
      }
    });
    assertThat(diezCobran(balance)).isEqualTo(10);
    assertThat(balance.remaining()).isEqualTo(3000);
  }

  @Test
  void compararYCambiarCobraSoloCuatro() throws Exception {
    var balance = new AtomicBalance(4000);
    assertThat(diezCobran(balance)).isEqualTo(4);
    assertThat(balance.remaining()).isZero();
  }

  @Test
  void deAUnaGeneracionALaVez() throws Exception {
    var gate = new MemoryGate(new AtomicBalance(4000), Duration.ofSeconds(5));
    var dentro = new AtomicInteger();
    var maximo = new AtomicInteger();
    try (var pool = Executors.newVirtualThreadPerTaskExecutor()) {
      var tareas = new ArrayList<Future<MemoryGate.Outcome>>();
      for (String user : List.of("ana", "beto", "carla", "dario", "elena")) {
        tareas.add(pool.submit(() -> gate.run(user, 277, () -> {
          maximo.accumulateAndGet(dentro.incrementAndGet(), Math::max);
          pausa(20);
          dentro.decrementAndGet();
          return 40;
        })));
      }
      for (var t : tareas) {
        assertThat(t.get(5, TimeUnit.SECONDS)).isEqualTo(MemoryGate.Outcome.DONE);
      }
    }
    assertThat(maximo.get()).isEqualTo(1);
  }

  @Test
  void quienSeCansaDeEsperarRecuperaSuReserva() throws Exception {
    var balance = new AtomicBalance(4000);
    var gate = new MemoryGate(balance, Duration.ofMillis(100));
    var adentro = new CountDownLatch(1);
    var soltar = new CountDownLatch(1);
    try (var pool = Executors.newVirtualThreadPerTaskExecutor()) {
      var ana = pool.submit(() -> gate.run("ana", 277, () -> {
        adentro.countDown();
        esperar(soltar);
        return 277;
      }));
      assertThat(adentro.await(5, TimeUnit.SECONDS)).isTrue();
      assertThat(gate.run("ana", 277, () -> 0)).isEqualTo(MemoryGate.Outcome.BUSY);
      assertThat(gate.run("beto", 277, () -> 0)).isEqualTo(MemoryGate.Outcome.TIMEOUT);
      soltar.countDown();
      ana.get(5, TimeUnit.SECONDS);
    }
    assertThat(balance.remaining()).isEqualTo(4000 - 277);
  }

  @Test
  void esperarElTurnoConElLockTomadoEsUnDeadlock() throws Exception {
    var gate = new LockedGate(4000);
    var anaAdentro = new CountDownLatch(1);
    var betoEnCamino = new CountDownLatch(1);
    var pool = Executors.newFixedThreadPool(2);
    try {
      Future<?> ana = pool.submit(() -> {
        gate.run(277, () -> {
          anaAdentro.countDown();
          esperar(betoEnCamino);
          pausa(200); // tiempo para que beto tome el lock y se quede pidiendo turno
          return 40;
        });
        return null;
      });
      assertThat(anaAdentro.await(5, TimeUnit.SECONDS)).isTrue();
      pool.submit(() -> {
        betoEnCamino.countDown();
        gate.run(277, () -> 40);
        return null;
      });
      assertThatThrownBy(() -> ana.get(2, TimeUnit.SECONDS)).isInstanceOf(TimeoutException.class);
    } finally {
      pool.shutdownNow(); // interrumpe a los dos: por eso lockInterruptibly
      assertThat(pool.awaitTermination(5, TimeUnit.SECONDS)).isTrue();
    }
  }

  private static void pausa(long ms) {
    try {
      Thread.sleep(ms);
    } catch (InterruptedException e) {
      Thread.currentThread().interrupt();
    }
  }

  private static void esperar(CountDownLatch latch) {
    try {
      latch.await(5, TimeUnit.SECONDS);
    } catch (InterruptedException e) {
      Thread.currentThread().interrupt();
    }
  }
}
