package lab.encargos;

import java.time.Duration;
import java.time.Instant;
import java.util.Optional;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Semaphore;
import java.util.concurrent.TimeUnit;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.SmartLifecycle;
import org.springframework.stereotype.Component;

@Component
public class Trabajadores implements SmartLifecycle {

    private static final Logger log = LoggerFactory.getLogger(Trabajadores.class);
    private static final Duration PAUSA = Duration.ofMillis(200);

    private final EncargoRepository encargos;
    private final Tarea tarea;
    private final String pod;
    private final Duration plazoApagado;
    private final Duration sinNoticias;
    private final boolean activos;
    private final Semaphore libres;

    private ExecutorService hilos;
    private Thread despachador;
    private volatile boolean corriendo;

    public Trabajadores(EncargoRepository encargos, Tarea tarea,
                        @Value("${HOSTNAME:local}") String pod,
                        @Value("${app.trabajadores.cuantos:8}") int cuantos,
                        @Value("${app.trabajadores.plazo-apagado:12s}") Duration plazoApagado,
                        @Value("${app.trabajadores.sin-noticias:30s}") Duration sinNoticias,
                        @Value("${app.trabajadores.activos:true}") boolean activos) {
        this.encargos = encargos;
        this.tarea = tarea;
        this.pod = pod;
        this.libres = new Semaphore(cuantos);
        this.plazoApagado = plazoApagado;
        this.sinNoticias = sinNoticias;
        this.activos = activos;
    }

    @Override
    public void start() {
        if (!activos) {
            return;
        }
        hilos = Executors.newVirtualThreadPerTaskExecutor();
        corriendo = true;
        despachador = Thread.ofVirtual().name("despachador").start(this::despachar);
    }

    private void despachar() {
        Instant proximaRecuperacion = Instant.now();
        while (corriendo) {
            boolean permiso = false;
            try {
                if (Instant.now().isAfter(proximaRecuperacion)) {
                    encargos.recuperar(sinNoticias);
                    proximaRecuperacion = Instant.now().plusSeconds(5);
                }
                permiso = libres.tryAcquire(PAUSA.toMillis(), TimeUnit.MILLISECONDS);
                if (!permiso || !corriendo) {
                    continue;
                }
                Optional<Encargo> tomado = encargos.tomar(pod);
                if (tomado.isPresent()) {
                    Encargo encargo = tomado.get();
                    hilos.submit(() -> atender(encargo));
                    permiso = false; // ahora lo devuelve atender()
                } else {
                    Thread.sleep(PAUSA);
                }
            } catch (InterruptedException e) {
                return;
            } catch (RuntimeException e) {
                log.warn("no se pudo tomar un encargo: {}", e.getMessage());
                pausar();
            } finally {
                if (permiso) {
                    libres.release();
                }
            }
        }
    }

    private void atender(Encargo encargo) {
        try {
            tarea.hacer(encargo);
            encargos.terminar(encargo.id(), pod);
        } catch (InterruptedException e) {
            log.info("apagado: suelto el encargo {}", encargo.id());
            encargos.soltar(encargo.id(), pod);
            Thread.currentThread().interrupt();
        } catch (RuntimeException e) {
            log.warn("el encargo {} falló: {}", encargo.id(), e.getMessage());
            encargos.soltar(encargo.id(), pod);
        } finally {
            libres.release();
        }
    }

    private void pausar() {
        try {
            Thread.sleep(Duration.ofSeconds(1));
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
    }

    @Override
    public void stop() {
        if (!corriendo) {
            return;
        }
        corriendo = false;
        try {
            // Sin interrumpir: si está en medio de un tomar(), que termine y lo entregue.
            despachador.join();
            hilos.shutdown();
            if (!hilos.awaitTermination(plazoApagado.toMillis(), TimeUnit.MILLISECONDS)) {
                log.warn("se acabó el plazo de apagado: interrumpo lo que queda");
                hilos.shutdownNow();
                hilos.awaitTermination(3, TimeUnit.SECONDS);
            }
        } catch (InterruptedException e) {
            hilos.shutdownNow();
            Thread.currentThread().interrupt();
        }
    }

    @Override
    public boolean isRunning() {
        return corriendo;
    }
}
