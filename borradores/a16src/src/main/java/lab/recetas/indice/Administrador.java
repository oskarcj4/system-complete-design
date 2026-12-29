package lab.recetas.indice;

import co.elastic.clients.elasticsearch.ElasticsearchClient;
import java.io.IOException;
import java.io.InputStream;
import lab.recetas.busqueda.BuscadorElastic;
import org.springframework.core.io.ClassPathResource;
import org.springframework.stereotype.Component;

/** Crear, mover el alias, refrescar, contar y borrar índices. */
@Component
public class Administrador {

    private final ElasticsearchClient es;

    public Administrador(ElasticsearchClient es) {
        this.es = es;
    }

    /** Crea el índice con la definición de resources/es/. Falla si ya existe. */
    public void crear(String nombre, String definicion) throws IOException {
        try (InputStream in = new ClassPathResource("es/" + definicion + ".json").getInputStream()) {
            es.indices().create(c -> c.index(nombre).withJson(in));
        }
    }

    /** La primera vez: crea recetas-v1 y le pone el alias. Se puede llamar las veces que sea. */
    public void preparar() throws IOException {
        if (!es.indices().exists(e -> e.index("recetas-v1")).value()
                && !es.indices().existsAlias(e -> e.name(BuscadorElastic.ALIAS)).value()) {
            crear("recetas-v1", "recetas-v1");
            es.indices().updateAliases(u -> u.actions(a -> a.add(
                    ad -> ad.index("recetas-v1").alias(BuscadorElastic.ALIAS))));
        }
    }

    /** Quitar y poner en una sola petición: ninguna búsqueda ve el alias vacío ni con dos índices. */
    public void moverAlias(String nuevo) throws IOException {
        es.indices().updateAliases(u -> u
                .actions(a -> a.remove(r -> r.index("recetas-*").alias(BuscadorElastic.ALIAS)))
                .actions(a -> a.add(ad -> ad.index(nuevo).alias(BuscadorElastic.ALIAS))));
    }

    /** ¿Es el índice al que apunta el alias? */
    public boolean activo(String nombre) throws IOException {
        return es.indices().existsAlias(e -> e.index(nombre).name(BuscadorElastic.ALIAS)).value();
    }

    public void refrescar(String nombre) throws IOException {
        es.indices().refresh(r -> r.index(nombre));
    }

    public long contar(String nombre) throws IOException {
        return es.count(c -> c.index(nombre)).count();
    }

    public void borrar(String nombre) throws IOException {
        es.indices().delete(d -> d.index(nombre).ignoreUnavailable(true));
    }
}
