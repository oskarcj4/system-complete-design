package lab.encargos;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.CyclicBarrier;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.Timeout;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.context.annotation.Import;
import org.springframework.jdbc.core.simple.JdbcClient;

// Sin los trabajadores de la aplicación: cada prueba arma los suyos.
@SpringBootTest(properties = "app.trabajadores.activos=false")
@Import(TestcontainersConfig.class)
@Timeout(60)
class TrabajadoresTest {

    @Autowired
    EncargoRepository encargos;

    @Autowired
    JdbcClient jdbc;

    @BeforeEach
    void vaciar() {
        jdbc.sql("DELETE FROM encargos").update();
    }

    private long cuantos(String estado) {
        return jdbc.sql("SELECT count(*) FROM encargos WHERE estado = ?")
                .param(estado).query(Long.class).single();
    }

    private Trabajadores trabajadores(Tarea tarea, Duration plazo) {
        return new Trabajadores(encargos, tarea, "prueba", 4, plazo, Duration.ofSeconds(60), true);
    }

    @Test
    void nadieTomaElMismoEncargoDosVeces() throws Exception {
        for (int i = 0; i < 100; i++) {
            encargos.encolar(1);
        }
        var salida = new CyclicBarrier(8);
        List<Long> tomados = new ArrayList<>();
        try (var hilos = Executors.newFixedThreadPool(8)) {
            List<Future<List<Long>>> resultados = new ArrayList<>();
            for (int i = 0; i < 8; i++) {
                String pod = "pod-" + i;
                resultados.add(hilos.submit(() -> {
                    salida.await(10, TimeUnit.SECONDS);
                    var mios = new ArrayList<Long>();
                    for (var e = encargos.tomar(pod); e.isPresent(); e = encargos.tomar(pod)) {
                        mios.add(e.get().id());
                    }
                    return mios;
                }));
            }
            for (var resultado : resultados) {
                tomados.addAll(resultado.get(30, TimeUnit.SECONDS));
            }
        }
        assertThat(tomados).hasSize(100).doesNotHaveDuplicates();
    }

    @Test
    void elApagadoEsperaLoQueEstaEnVuelo() throws Exception {
        for (int i = 0; i < 3; i++) {
            encargos.encolar(1);
        }
        var entraron = new CountDownLatch(3);
        var seguir = new CountDownLatch(1);
        var t = trabajadores(e -> {
            entraron.countDown();
            seguir.await();
        }, Duration.ofSeconds(20));
        t.start();
        assertThat(entraron.await(10, TimeUnit.SECONDS)).isTrue();

        var apagado = CompletableFuture.runAsync(t::stop);
        assertThatThrownBy(() -> apagado.get(500, TimeUnit.MILLISECONDS))
                .isInstanceOf(TimeoutException.class);

        seguir.countDown();
        apagado.get(10, TimeUnit.SECONDS);
        assertThat(cuantos("hecho")).isEqualTo(3);
    }

    @Test
    void siSeAcabaElPlazoElEncargoVuelveALaCola() throws Exception {
        for (int i = 0; i < 3; i++) {
            encargos.encolar(1);
        }
        var entraron = new CountDownLatch(3);
        var nunca = new CountDownLatch(1);
        var t = trabajadores(e -> {
            entraron.countDown();
            nunca.await();
        }, Duration.ofMillis(300));
        t.start();
        assertThat(entraron.await(10, TimeUnit.SECONDS)).isTrue();

        t.stop();

        assertThat(cuantos("pendiente")).isEqualTo(3);
        assertThat(cuantos("en_curso")).isZero();
    }

    @Test
    void unEncargoHuerfanoSeRecuperaYElPodViejoYaNoLoPuedeTerminar() {
        long id = encargos.encolar(1).id();
        encargos.tomar("muerto");
        jdbc.sql("UPDATE encargos SET tomado_en = now() - interval '5 minutes'").update();

        assertThat(encargos.recuperar(Duration.ofSeconds(30))).isEqualTo(1);
        assertThat(encargos.terminar(id, "muerto")).isZero();
        assertThat(cuantos("pendiente")).isEqualTo(1);
    }
}
