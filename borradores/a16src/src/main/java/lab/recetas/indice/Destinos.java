package lab.recetas.indice;

import java.util.List;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Repository;
import org.springframework.transaction.annotation.Transactional;

/**
 * La lista de índices a los que se escribe. El relay toma un advisory lock compartido mientras dura su lote;
 * cambiar la lista pide el mismo lock en exclusiva, así que espera a los lotes que ya empezaron.
 * Son locks de transacción (xact): funcionan detrás de PgBouncer en modo transaction.
 */
@Repository
public class Destinos {

    private static final long LOCK = 16_000_001L;

    private final JdbcClient jdbc;

    public Destinos(JdbcClient jdbc) {
        this.jdbc = jdbc;
    }

    /** Llamar dentro de una transacción: la lista no cambia hasta que termine. */
    public List<String> fijar() {
        jdbc.sql("SELECT pg_advisory_xact_lock_shared(:k)::text").param("k", LOCK).query(String.class).optional();
        return jdbc.sql("SELECT nombre FROM destinos_indice ORDER BY nombre").query(String.class).list();
    }

    @Transactional
    public void agregar(String nombre) {
        excluir();
        jdbc.sql("INSERT INTO destinos_indice (nombre) VALUES (:n)").param("n", nombre).update();
    }

    @Transactional
    public void quitar(String nombre) {
        excluir();
        jdbc.sql("DELETE FROM destinos_indice WHERE nombre = :n").param("n", nombre).update();
    }

    public void marcarListo(String nombre) {
        jdbc.sql("UPDATE destinos_indice SET listo = true WHERE nombre = :n").param("n", nombre).update();
    }

    public boolean listo(String nombre) {
        return jdbc.sql("SELECT listo FROM destinos_indice WHERE nombre = :n").param("n", nombre)
                .query(Boolean.class).optional().orElse(false);
    }

    private void excluir() {
        jdbc.sql("SELECT pg_advisory_xact_lock(:k)::text").param("k", LOCK).query(String.class).optional();
    }
}
