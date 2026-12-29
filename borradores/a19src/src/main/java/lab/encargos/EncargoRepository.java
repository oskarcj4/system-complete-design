package lab.encargos;

import java.util.Optional;

import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Repository;

@Repository
public class EncargoRepository {

    private static final String COLUMNAS = "id, duracion_ms, estado, tomado_por";

    private final JdbcClient jdbc;

    public EncargoRepository(JdbcClient jdbc) {
        this.jdbc = jdbc;
    }

    public Encargo crear(int duracionMs, String pod) {
        return jdbc.sql("""
                INSERT INTO encargos (duracion_ms, estado, tomado_por, tomado_en)
                VALUES (?, 'en_curso', ?, now())
                RETURNING %s""".formatted(COLUMNAS))
                .params(duracionMs, pod)
                .query(Encargo.class)
                .single();
    }

    public Encargo terminar(long id) {
        return jdbc.sql("""
                UPDATE encargos SET estado = 'hecho', terminado_en = now()
                WHERE id = ?
                RETURNING %s""".formatted(COLUMNAS))
                .param(id)
                .query(Encargo.class)
                .single();
    }

    public Optional<Encargo> buscar(long id) {
        return jdbc.sql("SELECT " + COLUMNAS + " FROM encargos WHERE id = ?")
                .param(id)
                .query(Encargo.class)
                .optional();
    }
}
