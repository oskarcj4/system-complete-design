package lab.cdn;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicInteger;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.Timeout;

@Timeout(20)
class ImagenServiceConcurrenciaTest {

    private static final Foto FOTO = new Foto(1, 1);

    private static ImagenService servicio(Renderizador r, int maxRenders, Duration plazo) {
        var props = new CdnProps("x", Duration.ofSeconds(60), Duration.ZERO, false, maxRenders, plazo);
        return new ImagenService(r, props);
    }

    private static void aguardar(CountDownLatch cierre) {
        try {
            cierre.await(10, TimeUnit.SECONDS);
        } catch (InterruptedException e) {
            throw new IllegalStateException(e);
        }
    }

    /** Arranca n hilos a la vez y vuelve cuando todos están esperando algo con plazo. */
    private static List<Thread> alAsalto(int n, Runnable tarea) throws InterruptedException {
        CountDownLatch salida = new CountDownLatch(1);
        List<Thread> hilos = new ArrayList<>();
        for (int i = 0; i < n; i++) {
            hilos.add(Thread.ofPlatform().start(() -> {
                try {
                    salida.await();
                } catch (InterruptedException e) {
                    return;
                }
                tarea.run();
            }));
        }
        salida.countDown();
        while (!hilos.stream().allMatch(h -> h.getState() == Thread.State.TIMED_WAITING)) {
            Thread.sleep(5);
        }
        return hilos;
    }

    @Test
    void cincuentaPeticionesIgualesGeneranUnaVez() throws Exception {
        CountDownLatch cierre = new CountDownLatch(1);
        AtomicInteger renders = new AtomicInteger();
        AtomicInteger respuestas = new AtomicInteger();
        ImagenService servicio = servicio((f, w) -> {
            renders.incrementAndGet();
            aguardar(cierre);
            return new byte[] {1};
        }, 100, Duration.ofSeconds(15));

        List<Thread> hilos = alAsalto(50, () -> {
            servicio.obtener(FOTO, 320);
            respuestas.incrementAndGet();
        });
        cierre.countDown();
        for (Thread h : hilos) {
            h.join();
        }

        assertThat(renders).hasValue(1);
        assertThat(respuestas).hasValue(50);
    }

    @Test
    void unRenderQueFallaNoQuedaEnElMapa() {
        AtomicInteger intentos = new AtomicInteger();
        ImagenService servicio = servicio((f, w) -> {
            if (intentos.incrementAndGet() == 1) {
                throw new IllegalStateException("disco lleno");
            }
            return new byte[] {1};
        }, 1, Duration.ofSeconds(1));

        assertThatThrownBy(() -> servicio.obtener(FOTO, 320)).hasMessage("disco lleno");
        // Con un permiso y una sola clave: si algo se quedó tomado, esto no responde.
        assertThat(servicio.obtener(FOTO, 320)).containsExactly(1);
    }

    @Test
    void quienSeCansaDeEsperarNoCancelaAlQueGenera() throws Exception {
        CountDownLatch cierre = new CountDownLatch(1);
        ImagenService servicio = servicio((f, w) -> {
            aguardar(cierre);
            return new byte[] {7};
        }, 4, Duration.ofMillis(200));
        List<byte[]> delLider = new ArrayList<>();
        Thread lider = alAsalto(1, () -> delLider.add(servicio.obtener(FOTO, 320))).getFirst();

        assertThatThrownBy(() -> servicio.obtener(FOTO, 320)).isInstanceOf(Sobrecarga.class);
        cierre.countDown();
        lider.join();

        assertThat(delLider).singleElement().satisfies(b -> assertThat(b).containsExactly(7));
    }

    @Test
    void nuncaGeneraMasDeDosALaVez() throws Exception {
        CountDownLatch cierre = new CountDownLatch(1);
        AtomicInteger activos = new AtomicInteger();
        AtomicInteger maximo = new AtomicInteger();
        AtomicInteger siguiente = new AtomicInteger();
        ImagenService servicio = servicio((f, w) -> {
            maximo.accumulateAndGet(activos.incrementAndGet(), Math::max);
            aguardar(cierre);
            activos.decrementAndGet();
            return new byte[] {1};
        }, 2, Duration.ofSeconds(15));

        // Seis fotos distintas: el single-flight no las junta, solo el semáforo las frena.
        List<Thread> hilos = alAsalto(6,
                () -> servicio.obtener(new Foto(siguiente.incrementAndGet(), 1), 320));
        cierre.countDown();
        for (Thread h : hilos) {
            h.join();
        }

        assertThat(maximo).hasValue(2);
    }
}
