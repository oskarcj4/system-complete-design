package lab.cdn;

import java.time.Duration;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.Semaphore;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;
import org.springframework.stereotype.Service;

/**
 * Versión con hilos: las peticiones simultáneas por la misma imagen comparten un render
 * (single-flight) y nunca se generan más de maxRenders a la vez.
 */
@Service
public class ImagenService {

    private final Renderizador renderizador;
    private final Semaphore permisos;
    private final Duration plazo;
    private final ConcurrentHashMap<String, CompletableFuture<byte[]>> enVuelo = new ConcurrentHashMap<>();

    public ImagenService(Renderizador renderizador, CdnProps props) {
        this.renderizador = renderizador;
        this.permisos = new Semaphore(props.maxRenders());
        this.plazo = props.plazoRender();
    }

    public byte[] obtener(Foto foto, int ancho) {
        String clave = foto.id() + ":" + foto.version() + ":" + ancho;
        CompletableFuture<byte[]> propio = new CompletableFuture<>();
        CompletableFuture<byte[]> enCurso = enVuelo.putIfAbsent(clave, propio);
        if (enCurso != null) {
            return esperar(enCurso);
        }
        try {
            byte[] bytes = generar(foto, ancho);
            propio.complete(bytes);
            return bytes;
        } catch (RuntimeException | Error e) {
            propio.completeExceptionally(e);
            throw e;
        } finally {
            // También si falló: un error no se queda pegado a la clave.
            enVuelo.remove(clave, propio);
        }
    }

    /** get con plazo no cancela el futuro: quien se cansa de esperar se va solo. */
    private byte[] esperar(CompletableFuture<byte[]> enCurso) {
        try {
            return enCurso.get(plazo.toMillis(), TimeUnit.MILLISECONDS);
        } catch (TimeoutException e) {
            throw new Sobrecarga("el render en curso no terminó a tiempo");
        } catch (ExecutionException e) {
            if (e.getCause() instanceof RuntimeException causa) {
                throw causa;
            }
            throw new IllegalStateException(e.getCause());
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new Sobrecarga("espera interrumpida");
        }
    }

    private byte[] generar(Foto foto, int ancho) {
        try {
            if (!permisos.tryAcquire(plazo.toMillis(), TimeUnit.MILLISECONDS)) {
                throw new Sobrecarga("demasiados renders a la vez");
            }
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new Sobrecarga("espera interrumpida");
        }
        try {
            return renderizador.render(foto, ancho);
        } finally {
            permisos.release();
        }
    }
}
