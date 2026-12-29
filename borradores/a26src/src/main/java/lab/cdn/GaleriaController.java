package lab.cdn;

import java.time.Duration;
import java.util.List;
import java.util.stream.Collectors;
import org.springframework.http.CacheControl;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class GaleriaController {

    public record Entrada(int id, int version, String url) {
    }

    private final Catalogo catalogo;
    private final Contadores contadores;

    public GaleriaController(Catalogo catalogo, Contadores contadores) {
        this.catalogo = catalogo;
        this.contadores = contadores;
    }

    @GetMapping("/fotos")
    public ResponseEntity<List<Entrada>> fotos(
            @RequestHeader(value = HttpHeaders.IF_NONE_MATCH, required = false) String siNo) {
        contadores.peticion();
        List<Foto> fotos = catalogo.todas();
        String etag = "\"g" + fotos.stream()
                .map(f -> Integer.toString(f.version()))
                .collect(Collectors.joining("-")) + "\"";
        CacheControl politica = CacheControl.maxAge(Duration.ofSeconds(5))
                .cachePublic()
                .staleWhileRevalidate(Duration.ofSeconds(30));
        if (Condicional.coincide(siNo, etag)) {
            return ResponseEntity.status(HttpStatus.NOT_MODIFIED)
                    .cacheControl(politica).eTag(etag).build();
        }
        List<Entrada> cuerpo = fotos.stream()
                .map(f -> new Entrada(f.id(), f.version(),
                        "/img/" + f.id() + "?w=640&v=" + f.version()))
                .toList();
        return ResponseEntity.ok().cacheControl(politica).eTag(etag).body(cuerpo);
    }
}
