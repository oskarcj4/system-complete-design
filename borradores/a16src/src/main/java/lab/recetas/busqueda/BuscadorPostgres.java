package lab.recetas.busqueda;

import java.sql.Types;
import java.util.List;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Component;

/** Búsqueda completa, con tolerancia a erratas y autocompletado, sin salir de PostgreSQL. */
@Component
public class BuscadorPostgres {

    private final JdbcClient jdbc;

    public BuscadorPostgres(JdbcClient jdbc) {
        this.jdbc = jdbc;
    }

    public List<Acierto> buscar(Filtros f) {
        return jdbc.sql("""
                        SELECT id, titulo, dieta, minutos,
                               ts_rank_cd(busqueda, websearch_to_tsquery('es_recetas', :q), 32)
                                 + word_similarity(lower(f_unaccent(:q)), titulo_plano) AS puntos,
                               ts_headline('es_recetas', ingredientes, websearch_to_tsquery('es_recetas', :q),
                                           'StartSel=[, StopSel=]') AS fragmento
                        FROM recetas
                        WHERE NOT borrada
                          AND (busqueda @@ websearch_to_tsquery('es_recetas', :q)
                               OR lower(f_unaccent(:q)) <% titulo_plano)
                          AND (CAST(:dieta AS text) IS NULL OR dieta = :dieta)
                          AND (CAST(:max AS int) IS NULL OR minutos <= :max)
                        ORDER BY puntos DESC, id
                        LIMIT :size""")
                .param("q", f.q())
                .param("dieta", f.dieta(), Types.VARCHAR)
                .param("max", f.maxMinutos(), Types.INTEGER)
                .param("size", f.size())
                .query((rs, n) -> new Acierto(rs.getLong("id"), rs.getString("titulo"), rs.getString("dieta"),
                        rs.getInt("minutos"), rs.getDouble("puntos"), rs.getString("fragmento")))
                .list();
    }

    /** Títulos en los que alguna palabra empieza por lo que se lleva escrito. */
    public List<String> sugerir(String prefijo) {
        // % y _ son comodines de LIKE: si el usuario los escribe, se buscan tal cual.
        String literal = prefijo.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_");
        return jdbc.sql("""
                        SELECT titulo FROM recetas
                        WHERE NOT borrada
                          AND (titulo_plano LIKE lower(f_unaccent(:p)) || '%'
                               OR titulo_plano LIKE '% ' || lower(f_unaccent(:p)) || '%')
                        ORDER BY valoraciones DESC, titulo
                        LIMIT 8""")
                .param("p", literal)
                .query(String.class)
                .list();
    }
}
