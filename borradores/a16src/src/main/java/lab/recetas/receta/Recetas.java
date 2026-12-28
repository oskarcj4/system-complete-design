package lab.recetas.receta;

import java.sql.ResultSet;
import java.sql.SQLException;
import java.util.Arrays;
import java.util.Collection;
import java.util.List;
import java.util.Optional;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Repository;

/** El único lugar que escribe SQL sobre recetas. No hay DELETE: el rol de la api ni siquiera puede. */
@Repository
public class Recetas {

    private static final String COLUMNAS =
            "id, titulo, ingredientes, pasos, dieta, minutos, valoraciones, version, borrada";

    private final JdbcClient jdbc;

    public Recetas(JdbcClient jdbc) {
        this.jdbc = jdbc;
    }

    public long crear(RecetaNueva r) {
        // El trigger encola el evento en la misma transacción que este INSERT.
        return jdbc.sql("""
                        INSERT INTO recetas (titulo, ingredientes, pasos, dieta, minutos)
                        VALUES (:titulo, :ingredientes, :pasos, :dieta, :minutos)
                        RETURNING id""")
                .param("titulo", r.titulo())
                .param("ingredientes", String.join("\n", r.ingredientes()))
                .param("pasos", r.pasos())
                .param("dieta", r.dieta())
                .param("minutos", r.minutos())
                .query(Long.class)
                .single();
    }

    public boolean reemplazar(long id, RecetaNueva r) {
        return jdbc.sql("""
                        UPDATE recetas SET titulo = :titulo, ingredientes = :ingredientes, pasos = :pasos,
                               dieta = :dieta, minutos = :minutos
                        WHERE id = :id AND NOT borrada""")
                .param("id", id)
                .param("titulo", r.titulo())
                .param("ingredientes", String.join("\n", r.ingredientes()))
                .param("pasos", r.pasos())
                .param("dieta", r.dieta())
                .param("minutos", r.minutos())
                .update() == 1;
    }

    public boolean valorar(long id) {
        return jdbc.sql("UPDATE recetas SET valoraciones = valoraciones + 1 WHERE id = :id AND NOT borrada")
                .param("id", id)
                .update() == 1;
    }

    public boolean borrar(long id) {
        return jdbc.sql("UPDATE recetas SET borrada = true WHERE id = :id AND NOT borrada")
                .param("id", id)
                .update() == 1;
    }

    public Optional<Receta> buscar(long id) {
        return jdbc.sql("SELECT " + COLUMNAS + " FROM recetas WHERE id = :id")
                .param("id", id)
                .query(Recetas::fila)
                .optional();
    }

    /** El estado actual de varias recetas, borradas incluidas: el índice tiene que enterarse. */
    public List<Receta> todas(Collection<Long> ids) {
        return jdbc.sql("SELECT " + COLUMNAS + " FROM recetas WHERE id IN (:ids)")
                .param("ids", ids)
                .query(Recetas::fila)
                .list();
    }

    /** Un tramo del relleno: las siguientes después de 'desde', en orden de id. */
    public List<Receta> tramo(long desde, long hasta, int limite) {
        return jdbc.sql("SELECT " + COLUMNAS + """
                         FROM recetas WHERE id > :desde AND id <= :hasta ORDER BY id LIMIT :limite""")
                .param("desde", desde)
                .param("hasta", hasta)
                .param("limite", limite)
                .query(Recetas::fila)
                .list();
    }

    public long mayorId() {
        return jdbc.sql("SELECT coalesce(max(id), 0) FROM recetas").query(Long.class).single();
    }

    private static Receta fila(ResultSet rs, int n) throws SQLException {
        return new Receta(rs.getLong("id"), rs.getString("titulo"),
                Arrays.asList(rs.getString("ingredientes").split("\n")), rs.getString("pasos"),
                rs.getString("dieta"), rs.getInt("minutos"), rs.getInt("valoraciones"),
                rs.getLong("version"), rs.getBoolean("borrada"));
    }
}
