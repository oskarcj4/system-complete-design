package lab.banco;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.concurrent.BrokenBarrierException;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.CyclicBarrier;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;
import java.util.concurrent.atomic.AtomicInteger;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.Timeout;

/** Las fallas de concurrencia del banco. @Timeout convierte un bloqueo en una prueba roja y no en una colgada. */
@Timeout(value = 30, unit = TimeUnit.SECONDS)
class HilosTest extends BancoTest {

    @Test
    void lasGeneracionesVanDeVerdadEnParalelo() {
        var juntas = new CyclicBarrier(3);
        ollama.guion = intercambio -> {
            esperar(juntas);
            OllamaFalso.responderBien(intercambio);
        };

        assertThat(post("/api/banco", pedido(",\"repeticiones\":6,\"concurrencia\":3"))).hasStatusOk()
                .bodyJson().extractingPath("$.terminadas").isEqualTo(6);
    }

    @Test
    void elSemaforoNoDejaPasarMasDeLoPedido() {
        var enVuelo = new AtomicInteger();
        var maximo = new AtomicInteger();
        ollama.guion = intercambio -> {
            maximo.accumulateAndGet(enVuelo.incrementAndGet(), Math::max);
            Thread.sleep(100);
            enVuelo.decrementAndGet();
            OllamaFalso.responderBien(intercambio);
        };

        post("/api/banco", pedido(",\"repeticiones\":12,\"concurrencia\":3"));

        assertThat(maximo.get()).isLessThanOrEqualTo(3);
        assertThat(ollama.pedidos).hasSize(12);
    }

    @Test
    void unMotorConColaCortaRechazaLoQueSobra() {
        var libres = new AtomicInteger(2);
        var llegaronTodas = new CountDownLatch(5);
        ollama.guion = intercambio -> {
            boolean entra = libres.getAndDecrement() > 0;
            llegaronTodas.countDown();
            llegaronTodas.await(10, TimeUnit.SECONDS);
            if (entra) {
                OllamaFalso.responderBien(intercambio);
            } else {
                OllamaFalso.error(503, "server busy").atender(intercambio);
            }
        };

        assertThat(post("/api/banco", pedido(",\"repeticiones\":5,\"concurrencia\":5"))).bodyJson()
                .hasPathSatisfying("$.terminadas", v -> v.assertThat().isEqualTo(2))
                .hasPathSatisfying("$.fallos.COLA_LLENA", v -> v.assertThat().isEqualTo(3));
    }

    @Test
    void cadaPermisoSeDevuelveAunqueLaGeneracionFalle() {
        ollama.guion = OllamaFalso.error(500, "boom");

        // Con release() fuera del finally, la tercera generación esperaría para siempre.
        assertThat(post("/api/banco", pedido(",\"repeticiones\":6,\"concurrencia\":2,\"plazoTotalS\":10")))
                .bodyJson().extractingPath("$.fallos.MOTOR").isEqualTo(6);
    }

    @Test
    void elPlazoGlobalCancelaLoQueFalta() {
        var fin = new CountDownLatch(1);
        ollama.guion = intercambio -> fin.await(20, TimeUnit.SECONDS);
        try {
            assertThat(post("/api/banco", pedido(",\"repeticiones\":4,\"concurrencia\":2,\"plazoTotalS\":1")))
                    .hasStatusOk().bodyJson().extractingPath("$.fallos.CANCELADA").isEqualTo(4);
            // Las dos que esperaban el semáforo nunca llegaron al motor.
            assertThat(ollama.pedidos).hasSize(2);
        } finally {
            fin.countDown();
        }
    }

    private static void esperar(CyclicBarrier barrera)
            throws InterruptedException, BrokenBarrierException, TimeoutException {
        barrera.await(5, TimeUnit.SECONDS);
    }
}
