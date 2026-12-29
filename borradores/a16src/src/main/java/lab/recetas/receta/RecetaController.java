package lab.recetas.receta;

import jakarta.validation.Valid;
import java.net.URI;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

/** Escribir solo toca PostgreSQL: con Elasticsearch caído, todo esto sigue funcionando. */
@RestController
@RequestMapping("/recetas")
public class RecetaController {

    private final Recetas recetas;

    public RecetaController(Recetas recetas) {
        this.recetas = recetas;
    }

    @PostMapping
    public ResponseEntity<Receta> crear(@Valid @RequestBody RecetaNueva nueva) {
        long id = recetas.crear(nueva);
        return ResponseEntity.created(URI.create("/recetas/" + id)).body(leer(id));
    }

    @GetMapping("/{id}")
    public Receta leer(@PathVariable long id) {
        return recetas.buscar(id).filter(r -> !r.borrada()).orElseThrow(RecetaController::noExiste);
    }

    @PutMapping("/{id}")
    public Receta reemplazar(@PathVariable long id, @Valid @RequestBody RecetaNueva nueva) {
        if (!recetas.reemplazar(id, nueva)) {
            throw noExiste();
        }
        return leer(id);
    }

    @PostMapping("/{id}/valoraciones")
    public ResponseEntity<Void> valorar(@PathVariable long id) {
        if (!recetas.valorar(id)) {
            throw noExiste();
        }
        return ResponseEntity.noContent().build();
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> borrar(@PathVariable long id) {
        if (!recetas.borrar(id)) {
            throw noExiste();
        }
        return ResponseEntity.noContent().build();
    }

    private static ResponseStatusException noExiste() {
        return new ResponseStatusException(HttpStatus.NOT_FOUND, "no existe esa receta");
    }
}
