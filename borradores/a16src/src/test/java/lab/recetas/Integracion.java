package lab.recetas;

import co.elastic.clients.elasticsearch.ElasticsearchClient;
import java.io.IOException;
import java.util.List;
import lab.recetas.indice.Administrador;
import lab.recetas.indice.Relay;
import lab.recetas.receta.RecetaNueva;
import lab.recetas.receta.Recetas;
import org.junit.jupiter.api.BeforeEach;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.context.annotation.Import;
import org.springframework.jdbc.core.simple.JdbcClient;

/** Base de todas las pruebas: base vacía, índices vacíos y el relay apagado. */
@SpringBootTest(properties = {
        "lab.relay.activo=false",
        "lab.admin-token=prueba",
        "DB_APP_PASSWORD=prueba", "DB_OWNER_PASSWORD=prueba", "ELASTIC_PASSWORD=prueba", "ADMIN_TOKEN=prueba"
})
@AutoConfigureMockMvc
@Import(Contenedores.class)
abstract class Integracion {

    @Autowired Recetas recetas;
    @Autowired Relay relay;
    @Autowired Administrador administrador;
    @Autowired ElasticsearchClient es;
    @Autowired JdbcClient jdbc;

    @BeforeEach
    void limpiar() throws IOException {
        // El ServiceConnection entra como dueño: puede truncar. La api, en cambio, no puede.
        jdbc.sql("TRUNCATE outbox_busqueda, recetas, destinos_indice RESTART IDENTITY CASCADE").update();
        jdbc.sql("INSERT INTO destinos_indice (nombre, listo) VALUES ('recetas-v1', true)").update();
        for (String indice : List.of("recetas-v1", "recetas-v2")) {
            administrador.borrar(indice);
        }
        administrador.preparar();
    }

    long crear(String titulo, String... ingredientes) {
        return recetas.crear(new RecetaNueva(titulo, List.of(ingredientes), "Mezclar y cocinar.",
                "vegetariana", 30));
    }

    /** Vacía la outbox y hace visibles las escrituras (Elasticsearch refresca cada segundo). */
    void indexar() throws IOException {
        while (relay.unLote() > 0) {
            // hasta vaciar
        }
        administrador.refrescar("recetas");
    }

    long pendientes() {
        return jdbc.sql("SELECT count(*) FROM outbox_busqueda").query(Long.class).single();
    }
}
