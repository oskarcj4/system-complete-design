package lab.banco.banco;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.concurrent.Callable;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.Semaphore;
import java.util.concurrent.TimeUnit;
import lab.banco.generacion.FalloGeneracion;
import lab.banco.generacion.Generador;
import lab.banco.generacion.Medicion;
import lab.banco.generacion.Pedido;
import org.springframework.stereotype.Service;

/** La versión con hilos: una tarea por generación, un Semaphore para las que van en vuelo y un plazo global. */
@Service
public class BancoService {

    private final Generador generador;

    public BancoService(Generador generador) {
        this.generador = generador;
    }

    public Resumen correr(Corrida corrida) {
        var pedido = new Pedido(corrida.modelo(), corrida.prompt(), corrida.maxTokens(), null, corrida.sinCache());
        var permisos = new Semaphore(corrida.enVuelo());
        Callable<Medicion> tarea = () -> {
            // acquire() responde a la interrupción: la tarea cancelada mientras espera sale sin pedir nada al motor.
            permisos.acquire();
            try {
                return generador.generar(pedido);
            } finally {
                permisos.release();
            }
        };

        List<Medicion> ok = new ArrayList<>();
        Map<String, Integer> fallos = new TreeMap<>();
        long inicio = System.nanoTime();
        try (var hilos = Executors.newVirtualThreadPerTaskExecutor()) {
            // Al vencer el plazo, invokeAll cancela (interrumpe) las que no terminaron.
            List<Future<Medicion>> futuros = hilos.invokeAll(
                    Collections.nCopies(corrida.repeticiones(), tarea),
                    corrida.plazoTotal().toMillis(), TimeUnit.MILLISECONDS);
            // Un solo hilo, este, arma las colecciones: las tareas no comparten nada que se pueda modificar.
            for (Future<Medicion> futuro : futuros) {
                anotar(futuro, ok, fallos);
            }
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new IllegalStateException("La corrida se interrumpió", e);
        }
        long duracion = (System.nanoTime() - inicio) / 1_000_000;
        return Resumen.de(corrida.modelo(), corrida.repeticiones(), ok, fallos, duracion);
    }

    private static void anotar(Future<Medicion> futuro, List<Medicion> ok, Map<String, Integer> fallos)
            throws InterruptedException {
        if (futuro.isCancelled()) {
            fallos.merge("CANCELADA", 1, Integer::sum);
            return;
        }
        try {
            ok.add(futuro.get());
        } catch (ExecutionException e) {
            if (!(e.getCause() instanceof FalloGeneracion fallo)) {
                throw new IllegalStateException(e.getCause());
            }
            fallos.merge(fallo.tipo().name(), 1, Integer::sum);
        }
    }
}
