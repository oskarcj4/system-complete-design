package lab.recetas.admin;

import co.elastic.clients.elasticsearch._types.ElasticsearchException;
import java.io.IOException;
import java.time.Duration;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Semaphore;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;
import java.util.concurrent.atomic.AtomicLong;
import java.util.concurrent.atomic.AtomicReference;
import lab.recetas.indice.Indice;
import lab.recetas.receta.Receta;
import lab.recetas.receta.Recetas;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Component;

/**
 * El mismo relleno, con varios tramos a la vez. Un hilo virtual por tramo y un semáforo que limita cuántos
 * están en vuelo: el límite lo pone lo que aguantan Elasticsearch y el pool de conexiones, no la cantidad
 * de hilos.
 */
@Component
@ConditionalOnProperty(name = "lab.reindex.paralelo", havingValue = "true")
public class RellenoParalelo implements Relleno {

    private final Recetas recetas;
    private final Indice indice;
    private final int lote;
    private final int enVuelo;
    private final Duration plazo;

    public RellenoParalelo(Recetas recetas, Indice indice, @Value("${lab.reindex.lote}") int lote,
                           @Value("${lab.reindex.en-vuelo}") int enVuelo,
                           @Value("${lab.reindex.plazo}") Duration plazo) {
        this.recetas = recetas;
        this.indice = indice;
        this.lote = lote;
        this.enVuelo = enVuelo;
        this.plazo = plazo;
    }

    @Override
    public long rellenar(String destino) throws Exception {
        long limite = System.nanoTime() + plazo.toNanos();
        long mayor = recetas.mayorId();
        var cupos = new Semaphore(enVuelo);
        var total = new AtomicLong();
        var falla = new AtomicReference<Exception>();
        ExecutorService hilos = Executors.newVirtualThreadPerTaskExecutor();
        try {
            // Tramos por rango de id: (0, 500], (500, 1000]… Ningún hilo necesita saber lo que hizo otro.
            for (long desde = 0; desde < mayor && falla.get() == null; desde += lote) {
                // Se pide el cupo antes de crear la tarea: con 1 000 000 de recetas no hay 2 000 tareas en espera.
                if (!cupos.tryAcquire(limite - System.nanoTime(), TimeUnit.NANOSECONDS)) {
                    throw new TimeoutException("el relleno pasó el plazo de " + plazo);
                }
                long inicio = desde;
                long fin = Math.min(desde + lote, mayor);
                hilos.execute(() -> {
                    try {
                        total.addAndGet(tramo(destino, inicio, fin));
                    } catch (Exception e) {
                        falla.compareAndSet(null, e);
                    } finally {
                        cupos.release();
                    }
                });
            }
            hilos.shutdown();
            if (!hilos.awaitTermination(limite - System.nanoTime(), TimeUnit.NANOSECONDS)) {
                throw new TimeoutException("el relleno pasó el plazo de " + plazo);
            }
        } finally {
            // Si salimos por una excepción, se interrumpe lo que quede y se espera antes de borrar el índice.
            hilos.shutdownNow();
            hilos.awaitTermination(10, TimeUnit.SECONDS);
        }
        if (falla.get() != null) {
            throw falla.get();
        }
        return total.get();
    }

    /** Un tramo, con hasta 5 reintentos si Elasticsearch dice que está saturado (429). */
    private int tramo(String destino, long desde, long hasta) throws Exception {
        List<Receta> filas = recetas.tramo(desde, hasta, lote);
        for (int intento = 0; ; intento++) {
            try {
                Map<Long, String> fallas = indice.escribir(List.of(destino), filas);
                if (fallas.isEmpty()) {
                    return filas.size();
                }
                boolean saturado = fallas.values().stream().allMatch(f -> f.startsWith("429"));
                if (!saturado || intento == 5) {
                    throw new IllegalStateException("el índice rechazó documentos: " + fallas);
                }
            } catch (ElasticsearchException e) {
                if (e.status() != 429 || intento == 5) {
                    throw e;
                }
            } catch (IOException e) {
                if (intento == 5) {
                    throw e;
                }
            }
            // Repetir el tramo entero es seguro: lo ya escrito responde 409 por la versión externa.
            Thread.sleep(Duration.ofMillis(200L << intento));
        }
    }
}
