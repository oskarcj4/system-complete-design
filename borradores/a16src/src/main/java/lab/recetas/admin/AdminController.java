package lab.recetas.admin;

import co.elastic.clients.elasticsearch._types.ElasticsearchException;
import jakarta.validation.Valid;
import jakarta.validation.constraints.Pattern;
import java.util.List;
import java.util.Map;
import org.springframework.http.ResponseEntity;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/** Reindexar y mirar la cola. Detrás del filtro de X-Admin-Token. */
@RestController
@RequestMapping("/admin")
public class AdminController {

    public record Pedido(@Pattern(regexp = "recetas-[a-z0-9-]{1,30}") String nombre,
                         @Pattern(regexp = "recetas-v1|recetas-v2") String definicion) {
    }

    private final Reindexador reindexador;
    private final JdbcClient jdbc;

    public AdminController(Reindexador reindexador, JdbcClient jdbc) {
        this.reindexador = reindexador;
        this.jdbc = jdbc;
    }

    @GetMapping("/estado")
    public Map<String, Object> estado() {
        List<Map<String, Object>> destinos =
                jdbc.sql("SELECT nombre, listo FROM destinos_indice ORDER BY nombre").query().listOfRows();
        long pendientes = jdbc.sql("SELECT count(*) FROM outbox_busqueda WHERE intentos < 8")
                .query(Long.class).single();
        List<Map<String, Object>> muertos = jdbc.sql(
                        "SELECT id, receta_id, error FROM outbox_busqueda WHERE intentos >= 8 ORDER BY id LIMIT 20")
                .query().listOfRows();
        return Map.of("destinos", destinos, "pendientes", pendientes, "muertos", muertos);
    }

    @PostMapping("/indices")
    public Map<String, Object> construir(@Valid @RequestBody Pedido pedido) throws Exception {
        long escritas = reindexador.construir(pedido.nombre(), pedido.definicion());
        return Map.of("indice", pedido.nombre(), "escritas", escritas);
    }

    @PostMapping("/indices/{nombre}/activar")
    public ResponseEntity<Void> activar(@PathVariable String nombre) throws Exception {
        reindexador.activar(nombre);
        return ResponseEntity.noContent().build();
    }

    @DeleteMapping("/indices/{nombre}")
    public ResponseEntity<Void> retirar(@PathVariable @Pattern(regexp = "recetas-[a-z0-9-]{1,30}") String nombre)
            throws Exception {
        reindexador.retirar(nombre);
        return ResponseEntity.noContent().build();
    }

    /** Vuelve a poner en juego lo que agotó sus 8 intentos, después de arreglar la causa. */
    @PostMapping("/reintentar")
    public Map<String, Object> reintentar() {
        int filas = jdbc.sql("UPDATE outbox_busqueda SET intentos = 0, proximo = now() WHERE intentos >= 8")
                .update();
        return Map.of("reencolados", filas);
    }
}
