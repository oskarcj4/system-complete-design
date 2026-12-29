package lab.encargos;

import java.net.URI;

import jakarta.validation.Valid;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;

import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class EncargoController {

    public record Nuevo(@Min(1) @Max(10000) int duracionMs) {
    }

    private final EncargoRepository encargos;

    public EncargoController(EncargoRepository encargos) {
        this.encargos = encargos;
    }

    @PostMapping("/api/encargos")
    public ResponseEntity<Encargo> crear(@Valid @RequestBody Nuevo nuevo) {
        // Se guarda y se responde. El trabajo lo hace quien lo tome.
        Encargo encargo = encargos.encolar(nuevo.duracionMs());
        return ResponseEntity.accepted()
                .location(URI.create("/api/encargos/" + encargo.id()))
                .body(encargo);
    }

    @GetMapping("/api/encargos/{id}")
    public ResponseEntity<Encargo> buscar(@PathVariable long id) {
        return ResponseEntity.of(encargos.buscar(id));
    }
}
