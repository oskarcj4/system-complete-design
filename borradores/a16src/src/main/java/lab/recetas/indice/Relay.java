package lab.recetas.indice;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import lab.recetas.receta.Receta;
import lab.recetas.receta.Recetas;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;
import org.springframework.transaction.support.TransactionTemplate;

/** Lleva la outbox a Elasticsearch. Entrega al menos una vez; la versión externa hace que repetir no dañe. */
@Component
public class Relay {

    private static final Logger log = LoggerFactory.getLogger(Relay.class);

    private record Evento(long id, long recetaId) {
    }

    private final JdbcClient jdbc;
    private final TransactionTemplate tx;
    private final Recetas recetas;
    private final Destinos destinos;
    private final Indice indice;
    private final Administrador administrador;
    private final boolean activo;
    private final int lote;
    private volatile boolean preparado;

    public Relay(JdbcClient jdbc, TransactionTemplate tx, Recetas recetas, Destinos destinos, Indice indice,
                 Administrador administrador, @Value("${lab.relay.activo}") boolean activo,
                 @Value("${lab.relay.lote}") int lote) {
        this.jdbc = jdbc;
        this.tx = tx;
        this.recetas = recetas;
        this.destinos = destinos;
        this.indice = indice;
        this.administrador = administrador;
        this.activo = activo;
        this.lote = lote;
    }

    @Scheduled(fixedDelayString = "${lab.relay.intervalo}")
    void vuelta() {
        if (!activo) {
            return;
        }
        try {
            if (!preparado) {
                administrador.preparar();
                preparado = true;
            }
            while (unLote() == lote) {
                // Queda trabajo: no esperar al siguiente intervalo.
            }
        } catch (IOException | RuntimeException e) {
            log.warn("No pude indexar, lo reintento: {}", e.toString());
        }
    }

    /**
     * Un lote en una sola transacción. Si Elasticsearch no responde o el proceso muere, hay rollback y los
     * eventos vuelven a estar disponibles: no se gasta ningún intento.
     */
    public int unLote() {
        return tx.execute(estado -> {
            List<String> indices = destinos.fijar();
            List<Evento> eventos = jdbc.sql("""
                            SELECT id, receta_id FROM outbox_busqueda
                            WHERE intentos < 8 AND proximo <= now()
                            ORDER BY id LIMIT :n
                            FOR UPDATE SKIP LOCKED""")
                    .param("n", lote)
                    .query((rs, n) -> new Evento(rs.getLong("id"), rs.getLong("receta_id")))
                    .list();
            if (eventos.isEmpty()) {
                return 0;
            }
            // Diez cambios de la misma receta son una sola escritura: se envía su estado actual.
            Set<Long> ids = new LinkedHashSet<>();
            eventos.forEach(e -> ids.add(e.recetaId()));
            List<Receta> actuales = recetas.todas(ids);
            Map<Long, String> fallas = escribir(indices, actuales);
            for (Evento e : eventos) {
                String error = fallas.get(e.recetaId());
                if (error == null) {
                    jdbc.sql("DELETE FROM outbox_busqueda WHERE id = :id").param("id", e.id()).update();
                } else {
                    // Rechazo del documento: se reintenta con espera creciente, hasta 8 veces.
                    jdbc.sql("""
                                    UPDATE outbox_busqueda
                                    SET intentos = intentos + 1, error = :error,
                                        proximo = now() + make_interval(secs => power(2, intentos))
                                    WHERE id = :id""")
                            .param("error", error).param("id", e.id()).update();
                }
            }
            return eventos.size();
        });
    }

    private Map<Long, String> escribir(List<String> indices, List<Receta> actuales) {
        try {
            return indice.escribir(indices, actuales);
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }
}
