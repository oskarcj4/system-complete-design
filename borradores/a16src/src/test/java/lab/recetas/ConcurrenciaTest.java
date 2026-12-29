package lab.recetas;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import java.io.IOException;
import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentLinkedQueue;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;
import lab.recetas.admin.RellenoParalelo;
import lab.recetas.indice.Destinos;
import lab.recetas.indice.Indice;
import lab.recetas.indice.Relay;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.Timeout;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.transaction.support.TransactionTemplate;

/** Cada prueba suelta varios hilos a la vez. El @Timeout convierte un deadlock en una falla visible. */
@Timeout(60)
class ConcurrenciaTest extends Integracion {

    @Autowired Destinos destinos;
    @Autowired TransactionTemplate tx;

    @Test
    void veinteValoracionesALaVezDanVeinteVersionesSinPerderNinguna() throws Exception {
        long id = crear("Guiso", "lentejas");
        var salida = new CountDownLatch(1);
        try (ExecutorService hilos = Executors.newVirtualThreadPerTaskExecutor()) {
            List<Future<Boolean>> votos = new ArrayList<>();
            for (int i = 0; i < 20; i++) {
                votos.add(hilos.submit(() -> {
                    salida.await();
                    return recetas.valorar(id);
                }));
            }
            salida.countDown();
            for (Future<Boolean> v : votos) {
                assertThat(v.get()).isTrue();
            }
        }
        var receta = recetas.buscar(id).orElseThrow();
        assertThat(receta.valoraciones()).isEqualTo(20);
        assertThat(receta.version()).isEqualTo(21);
        assertThat(pendientes()).isEqualTo(21);   // el alta y las 20 valoraciones
    }

    @Test
    void cuatroRelaysSeRepartenLaOutboxSinRepetir() throws Exception {
        for (int i = 0; i < 100; i++) {
            crear("Sopa " + i, "caldo");
        }
        var escritas = new ConcurrentLinkedQueue<Long>();
        Indice anota = (indices, lista) -> {
            lista.forEach(r -> escritas.add(r.id()));
            return Map.of();
        };
        var relayDeAnotar = new Relay(jdbc, tx, recetas, destinos, anota, administrador, false, 10);
        var salida = new CountDownLatch(1);
        try (ExecutorService hilos = Executors.newVirtualThreadPerTaskExecutor()) {
            List<Future<?>> relays = new ArrayList<>();
            for (int i = 0; i < 4; i++) {
                relays.add(hilos.submit(() -> {
                    salida.await();
                    while (relayDeAnotar.unLote() > 0) {
                        // hasta que no quede nada libre
                    }
                    return null;
                }));
            }
            salida.countDown();
            for (Future<?> r : relays) {
                r.get();
            }
        }
        assertThat(escritas).hasSize(100).doesNotHaveDuplicates();
        assertThat(pendientes()).isZero();
    }

    @Test
    void agregarUnDestinoEsperaAlLoteQueYaEmpezo() throws Exception {
        crear("Guiso", "lentejas");
        var dentro = new CountDownLatch(1);
        var soltar = new CountDownLatch(1);
        Indice lento = (indices, lista) -> {
            dentro.countDown();
            try {
                soltar.await();
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();   // sin esto, el reintento ignoraría la cancelación
                throw new IOException(e);
            }
            return Map.of();
        };
        var relayLento = new Relay(jdbc, tx, recetas, destinos, lento, administrador, false, 10);
        try (ExecutorService hilos = Executors.newVirtualThreadPerTaskExecutor()) {
            Future<?> lote = hilos.submit(relayLento::unLote);
            assertThat(dentro.await(10, TimeUnit.SECONDS)).isTrue();
            Future<?> alta = hilos.submit(() -> destinos.agregar("recetas-v2"));
            // Sigue esperando el lock: ese lote leyó la lista sin recetas-v2.
            assertThatThrownBy(() -> alta.get(1, TimeUnit.SECONDS)).isInstanceOf(TimeoutException.class);
            soltar.countDown();
            lote.get(10, TimeUnit.SECONDS);
            alta.get(10, TimeUnit.SECONDS);
        }
    }

    @Test
    void elRellenoParaleloEscribeCadaRecetaUnaVezYNoPasaDelLimite() throws Exception {
        for (int i = 0; i < 95; i++) {
            crear("Sopa " + i, "caldo");
        }
        var escritas = new ConcurrentLinkedQueue<Long>();
        var enCurso = new java.util.concurrent.atomic.AtomicInteger();
        var maximo = new java.util.concurrent.atomic.AtomicInteger();
        Indice anota = (indices, lista) -> {
            maximo.accumulateAndGet(enCurso.incrementAndGet(), Math::max);
            try {
                Thread.sleep(50);
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();   // sin esto, el reintento ignoraría la cancelación
                throw new IOException(e);
            }
            lista.forEach(r -> escritas.add(r.id()));
            enCurso.decrementAndGet();
            return Map.of();
        };
        long total = new RellenoParalelo(recetas, anota, 10, 3, Duration.ofSeconds(30)).rellenar("x");
        assertThat(total).isEqualTo(95);
        assertThat(escritas).hasSize(95).doesNotHaveDuplicates();
        assertThat(maximo.get()).isBetween(1, 3);
    }

    @Test
    void siUnTramoFallaElRellenoEnteroFalla() {
        for (int i = 0; i < 50; i++) {
            crear("Sopa " + i, "caldo");
        }
        Indice falla = (indices, lista) -> lista.stream().anyMatch(r -> r.id() == 25)
                ? Map.of(25L, "400 mapper_parsing_exception")
                : Map.of();
        var relleno = new RellenoParalelo(recetas, falla, 10, 4, Duration.ofSeconds(30));
        assertThatThrownBy(() -> relleno.rellenar("x")).isInstanceOf(IllegalStateException.class);
    }

    @Test
    void unRellenoColgadoVencePorPlazoEnLugarDeEsperarParaSiempre() {
        for (int i = 0; i < 30; i++) {
            crear("Sopa " + i, "caldo");
        }
        Indice colgado = (indices, lista) -> {
            try {
                new CountDownLatch(1).await();
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();   // sin esto, el reintento ignoraría la cancelación
                throw new IOException(e);
            }
            return Map.of();
        };
        var relleno = new RellenoParalelo(recetas, colgado, 10, 2, Duration.ofSeconds(2));
        assertThatThrownBy(() -> relleno.rellenar("x")).isInstanceOf(TimeoutException.class);
    }
}
