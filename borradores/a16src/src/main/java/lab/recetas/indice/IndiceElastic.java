package lab.recetas.indice;

import co.elastic.clients.elasticsearch.ElasticsearchClient;
import co.elastic.clients.elasticsearch._types.VersionType;
import co.elastic.clients.elasticsearch.core.BulkRequest;
import co.elastic.clients.elasticsearch.core.bulk.BulkResponseItem;
import java.io.IOException;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import lab.recetas.receta.Receta;
import org.springframework.stereotype.Component;

/** Un solo bulk por lote, con la version de PostgreSQL como versión externa. */
@Component
public class IndiceElastic implements Indice {

    private final ElasticsearchClient es;

    public IndiceElastic(ElasticsearchClient es) {
        this.es = es;
    }

    @Override
    public Map<Long, String> escribir(List<String> indices, List<Receta> recetas) throws IOException {
        if (indices.isEmpty() || recetas.isEmpty()) {
            return Map.of();
        }
        var bulk = new BulkRequest.Builder();
        for (String indice : indices) {
            for (Receta r : recetas) {
                bulk.operations(op -> op.index(i -> i
                        .index(indice)
                        .id(String.valueOf(r.id()))
                        .versionType(VersionType.External)
                        .version(r.version())
                        .document(Documento.de(r))));
            }
        }
        Map<Long, String> fallas = new HashMap<>();
        for (BulkResponseItem item : es.bulk(bulk.build()).items()) {
            // 409: el índice ya tiene esta versión o una más nueva. No hay nada que hacer.
            if (item.error() != null && item.status() != 409) {
                fallas.put(Long.valueOf(item.id()), item.status() + " " + item.error().reason());
            }
        }
        return fallas;
    }
}
