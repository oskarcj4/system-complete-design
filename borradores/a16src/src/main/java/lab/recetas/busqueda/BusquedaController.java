package lab.recetas.busqueda;

import co.elastic.clients.elasticsearch._types.ElasticsearchException;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;
import java.io.IOException;
import java.util.List;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

/** motor=auto usa Elasticsearch y cae a PostgreSQL; motor=pg y motor=es sirven para compararlos. */
@RestController
public class BusquedaController {

    private static final Logger log = LoggerFactory.getLogger(BusquedaController.class);

    private final BuscadorPostgres pg;
    private final BuscadorElastic elastic;

    public BusquedaController(BuscadorPostgres pg, BuscadorElastic elastic) {
        this.pg = pg;
        this.elastic = elastic;
    }

    @GetMapping("/buscar")
    public Respuesta buscar(
            @RequestParam @Size(min = 1, max = 100) String q,
            @RequestParam(required = false) @Pattern(regexp = "omnivora|vegetariana|vegana") String dieta,
            @RequestParam(name = "max_min", required = false) @Min(1) Integer maxMinutos,
            @RequestParam(defaultValue = "10") @Min(1) @Max(50) int size,
            @RequestParam(defaultValue = "auto") @Pattern(regexp = "auto|pg|es") String motor) {
        var filtros = new Filtros(q, dieta, maxMinutos, size);
        if (motor.equals("pg")) {
            return new Respuesta("pg", false, pg.buscar(filtros));
        }
        try {
            return new Respuesta("es", false, elastic.buscar(filtros));
        } catch (IOException | ElasticsearchException e) {
            degradar(motor, e);
            return new Respuesta("pg", true, pg.buscar(filtros));
        }
    }

    @GetMapping("/sugerir")
    public List<String> sugerir(
            @RequestParam @Size(min = 2, max = 50) String q,
            @RequestParam(defaultValue = "auto") @Pattern(regexp = "auto|pg|es") String motor) {
        if (motor.equals("pg")) {
            return pg.sugerir(q);
        }
        try {
            return elastic.sugerir(q);
        } catch (IOException | ElasticsearchException e) {
            degradar(motor, e);
            return pg.sugerir(q);
        }
    }

    /**
     * Solo se cae a PostgreSQL si el problema es de Elasticsearch (red, plazo, 5xx, 429 o índice que aún no
     * existe). Un 400 es una consulta mal armada: es un bug nuestro y tiene que verse.
     */
    private void degradar(String motor, Exception e) {
        if (e instanceof ElasticsearchException es && es.status() < 500 && es.status() != 404 && es.status() != 429) {
            throw es;
        }
        if (motor.equals("es")) {
            throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE, "Elasticsearch no responde");
        }
        log.warn("Elasticsearch no responde, busco en PostgreSQL: {}", e.toString());
    }
}
