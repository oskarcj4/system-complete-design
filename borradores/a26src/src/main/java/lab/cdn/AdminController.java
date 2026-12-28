package lab.cdn;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.Map;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

@RestController
@RequestMapping("/admin")
public class AdminController {

    private final Catalogo catalogo;
    private final Contadores contadores;
    private final byte[] token;

    public AdminController(Catalogo catalogo, Contadores contadores, CdnProps props) {
        this.catalogo = catalogo;
        this.contadores = contadores;
        this.token = props.token().getBytes(StandardCharsets.UTF_8);
    }

    @PostMapping("/fotos/{id}/reemplazar")
    public Foto reemplazar(@PathVariable int id,
                           @RequestHeader(value = "X-Token", defaultValue = "") String recibido) {
        exigir(recibido);
        return catalogo.reemplazar(id)
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND));
    }

    @GetMapping("/contadores")
    public Map<String, Long> contadores(
            @RequestHeader(value = "X-Token", defaultValue = "") String recibido) {
        exigir(recibido);
        return Map.of("peticiones", contadores.peticiones(), "renders", contadores.renders());
    }

    @DeleteMapping("/contadores")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void reiniciar(@RequestHeader(value = "X-Token", defaultValue = "") String recibido) {
        exigir(recibido);
        contadores.reiniciar();
    }

    private void exigir(String recibido) {
        if (!MessageDigest.isEqual(token, recibido.getBytes(StandardCharsets.UTF_8))) {
            throw new ResponseStatusException(HttpStatus.UNAUTHORIZED);
        }
    }
}
