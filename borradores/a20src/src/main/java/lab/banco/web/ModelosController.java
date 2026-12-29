package lab.banco.web;

import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import java.util.List;
import lab.banco.modelos.OllamaAdmin;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/modelos")
public class ModelosController {

    public record Modelo(@NotBlank @Pattern(regexp = "[a-zA-Z0-9._:/-]{1,100}") String modelo) {
    }

    public record Estado(List<OllamaAdmin.EnDisco> enDisco, List<OllamaAdmin.EnMemoria> enMemoria) {
    }

    private final OllamaAdmin ollama;

    public ModelosController(OllamaAdmin ollama) {
        this.ollama = ollama;
    }

    @GetMapping
    public Estado estado() {
        return new Estado(ollama.enDisco(), ollama.enMemoria());
    }

    @PostMapping("/descargar")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void descargar(@Valid @RequestBody Modelo pedido) {
        ollama.descargar(pedido.modelo());
    }
}
