package lab.encargos;

import java.net.URI;

import jakarta.validation.Valid;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;

import org.springframework.beans.factory.annotation.Value;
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
    private final String pod;

    public EncargoController(EncargoRepository encargos,
                             @Value("${HOSTNAME:local}") String pod) {
        this.encargos = encargos;
        this.pod = pod;
    }

    @PostMapping("/api/encargos")
    public ResponseEntity<Encargo> crear(@Valid @RequestBody Nuevo nuevo) throws InterruptedException {
        Encargo tomado = encargos.crear(nuevo.duracionMs(), pod);
        // El "trabajo" es esperar. El request dura lo que dura el encargo.
        Thread.sleep(tomado.duracionMs());
        Encargo hecho = encargos.terminar(tomado.id());
        return ResponseEntity.created(URI.create("/api/encargos/" + hecho.id())).body(hecho);
    }

    @GetMapping("/api/encargos/{id}")
    public ResponseEntity<Encargo> buscar(@PathVariable long id) {
        return ResponseEntity.of(encargos.buscar(id));
    }
}
