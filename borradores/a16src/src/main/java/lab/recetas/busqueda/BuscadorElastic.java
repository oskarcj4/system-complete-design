package lab.recetas.busqueda;

import co.elastic.clients.elasticsearch.ElasticsearchClient;
import co.elastic.clients.elasticsearch.core.search.Hit;
import java.io.IOException;
import java.io.StringReader;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import lab.recetas.indice.Documento;
import org.springframework.stereotype.Component;
import tools.jackson.databind.json.JsonMapper;

/**
 * Las consultas van como JSON, igual que en la documentación de Elasticsearch: así las puedes copiar a curl.
 * El texto del usuario nunca se concatena; lo escapa Jackson al serializar el mapa.
 */
@Component
public class BuscadorElastic {

    /** El alias de lectura. Nunca se consulta un índice por su nombre real. */
    public static final String ALIAS = "recetas";

    private final ElasticsearchClient es;
    private final JsonMapper json;

    public BuscadorElastic(ElasticsearchClient es, JsonMapper json) {
        this.es = es;
        this.json = json;
    }

    public List<Acierto> buscar(Filtros f) throws IOException {
        List<Object> filtros = new ArrayList<>();
        filtros.add(Map.of("term", Map.of("borrada", false)));
        if (f.dieta() != null) {
            filtros.add(Map.of("term", Map.of("dieta", f.dieta())));
        }
        if (f.maxMinutos() != null) {
            filtros.add(Map.of("range", Map.of("minutos", Map.of("lte", f.maxMinutos()))));
        }
        var texto = Map.of("multi_match", Map.of(
                "query", f.q(),
                "fields", List.of("titulo^3", "ingredientes^2", "pasos"),
                "fuzziness", "AUTO",
                "minimum_should_match", "2<75%"));
        var consulta = Map.of("function_score", Map.of(
                "query", Map.of("bool", Map.of("must", texto, "filter", filtros)),
                "field_value_factor", Map.of("field", "valoraciones", "modifier", "ln2p", "missing", 0),
                "boost_mode", "multiply"));
        var cuerpo = Map.of(
                "query", consulta,
                "highlight", Map.of("pre_tags", List.of("["), "post_tags", List.of("]"),
                        "fields", Map.of("ingredientes", Map.of())));
        var respuesta = es.search(s -> s.index(ALIAS).size(f.size())
                .withJson(new StringReader(json.writeValueAsString(cuerpo))), Documento.class);
        return respuesta.hits().hits().stream().map(BuscadorElastic::acierto).toList();
    }

    public List<String> sugerir(String prefijo) throws IOException {
        var cuerpo = Map.of(
                "query", Map.of("bool", Map.of(
                        "must", Map.of("multi_match", Map.of(
                                "query", prefijo,
                                "type", "bool_prefix",
                                "fields", List.of("titulo.auto", "titulo.auto._2gram", "titulo.auto._3gram"))),
                        "filter", Map.of("term", Map.of("borrada", false)))),
                "_source", List.of("titulo"));
        var respuesta = es.search(s -> s.index(ALIAS).size(8)
                .withJson(new StringReader(json.writeValueAsString(cuerpo))), Documento.class);
        return respuesta.hits().hits().stream().map(h -> h.source().titulo()).toList();
    }

    private static Acierto acierto(Hit<Documento> h) {
        Documento d = h.source();
        List<String> resaltado = h.highlight().get("ingredientes");
        String fragmento = resaltado == null ? String.join(", ", d.ingredientes()) : String.join(" … ", resaltado);
        double puntos = h.score() == null ? 0 : h.score();
        return new Acierto(d.id(), d.titulo(), d.dieta(), d.minutos(), puntos, fragmento);
    }
}
