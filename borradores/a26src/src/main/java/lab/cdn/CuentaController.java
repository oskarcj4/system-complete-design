package lab.cdn;

import java.util.List;
import org.springframework.http.CacheControl;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.CookieValue;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

/**
 * Una respuesta distinta por persona. La cookie "usuario" NO es autenticación:
 * solo sirve para ver qué pasa si una caché comparte esta respuesta.
 */
@RestController
public class CuentaController {

    public record Cuenta(String usuario, List<Integer> favoritas) {
    }

    private final Contadores contadores;
    private final boolean bug;

    public CuentaController(Contadores contadores, CdnProps props) {
        this.contadores = contadores;
        this.bug = props.bugPrivado();
    }

    @GetMapping("/privado/cuenta")
    public ResponseEntity<Cuenta> cuenta(@CookieValue(value = "usuario", required = false) String usuario) {
        contadores.peticion();
        if (usuario == null || usuario.isBlank()) {
            throw new ResponseStatusException(HttpStatus.UNAUTHORIZED);
        }
        int base = Math.floorMod(usuario.hashCode(), Catalogo.TOTAL);
        Cuenta cuenta = new Cuenta(usuario, List.of(base + 1, (base + 3) % Catalogo.TOTAL + 1));
        if (bug) {
            // El error: alguien copió las cabeceras de las imágenes.
            return ResponseEntity.ok()
                    .cacheControl(CacheControl.maxAge(java.time.Duration.ofMinutes(1)).cachePublic())
                    .body(cuenta);
        }
        return ResponseEntity.ok()
                .cacheControl(CacheControl.noStore().cachePrivate())
                .header(HttpHeaders.VARY, HttpHeaders.COOKIE)
                .body(cuenta);
    }
}
