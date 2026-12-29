package lab.encargos;

import java.time.Duration;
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

    public Encargo encolar(int duracionMs) {
        return jdbc.sql("""
                INSERT INTO encargos (duracion_ms, estado)
                VALUES (?, 'pendiente')
                RETURNING %s""".formatted(COLUMNAS))
                .param(duracionMs)
                .query(Encargo.class)
                .single();
    }

    /** Toma el pendiente más viejo que nadie más esté tomando en este momento. */
    public Optional<Encargo> tomar(String pod) {
        return jdbc.sql("""
                UPDATE encargos SET estado = 'en_curso', tomado_por = ?, tomado_en = now()
                WHERE id = (SELECT id FROM encargos
                            WHERE estado = 'pendiente'
                            ORDER BY id
                            LIMIT 1
                            FOR UPDATE SKIP LOCKED)
                RETURNING %s""".formatted(COLUMNAS))
                .param(pod)
                .query(Encargo.class)
                .optional();
    }

    /** Solo termina quien todavía lo tiene: devuelve 0 si se lo quitaron. */
    public int terminar(long id, String pod) {
        return jdbc.sql("""
                UPDATE encargos SET estado = 'hecho', terminado_en = now()
                WHERE id = ? AND estado = 'en_curso' AND tomado_por = ?""")
                .params(id, pod)
                .update();
    }

    public int soltar(long id, String pod) {
        return jdbc.sql("""
                UPDATE encargos SET estado = 'pendiente', tomado_por = NULL, tomado_en = NULL
                WHERE id = ? AND estado = 'en_curso' AND tomado_por = ?""")
                .params(id, pod)
                .update();
    }

    /** Para los pods que murieron sin soltar: SIGKILL, falta de memoria, un nodo caído. */
    public int recuperar(Duration sinNoticias) {
        return jdbc.sql("""
                UPDATE encargos SET estado = 'pendiente', tomado_por = NULL, tomado_en = NULL
                WHERE estado = 'en_curso' AND tomado_en < now() - make_interval(secs => ?)""")
                .param((double) sinNoticias.toSeconds())
                .update();
    }

    public Optional<Encargo> buscar(long id) {
        return jdbc.sql("SELECT " + COLUMNAS + " FROM encargos WHERE id = ?")
                .param(id)
                .query(Encargo.class)
                .optional();
    }
}
