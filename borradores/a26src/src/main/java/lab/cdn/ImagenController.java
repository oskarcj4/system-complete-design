package lab.cdn;

import java.time.Duration;
import java.util.Set;
import org.springframework.http.CacheControl;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

@RestController
public class ImagenController {

    /** Lista cerrada: un ancho libre deja crear entradas de caché sin fin. */
    static final Set<Integer> ANCHOS = Set.of(320, 640, 1200);

    private final Catalogo catalogo;
    private final ImagenService imagenes;
    private final Contadores contadores;
    private final CdnProps props;

    public ImagenController(Catalogo catalogo, ImagenService imagenes, Contadores contadores,
                            CdnProps props) {
        this.catalogo = catalogo;
        this.imagenes = imagenes;
        this.contadores = contadores;
        this.props = props;
    }

    @GetMapping("/img/{id}")
    public ResponseEntity<byte[]> imagen(
            @PathVariable int id,
            @RequestParam(defaultValue = "640") int w,
            @RequestParam(required = false) Integer v,
            @RequestHeader(value = HttpHeaders.IF_NONE_MATCH, required = false) String siNo) {
        contadores.peticion();
        if (!ANCHOS.contains(w)) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "w debe ser 320, 640 o 1200");
        }
        Foto foto = catalogo.buscar(id)
                .filter(f -> v == null || v == f.version())
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND));
        CacheControl politica = v == null ? sinVersion() : conVersion();
        String etag = foto.etag(w);
        if (Condicional.coincide(siNo, etag)) {
            // 304: ni se genera la imagen ni viajan bytes.
            return ResponseEntity.status(HttpStatus.NOT_MODIFIED)
                    .cacheControl(politica).eTag(etag).build();
        }
        return ResponseEntity.ok()
                .cacheControl(politica)
                .eTag(etag)
                .contentType(MediaType.IMAGE_JPEG)
                .body(imagenes.obtener(foto, w));
    }

    /** La URL puede cambiar de contenido: fresca poco tiempo y vencida aceptable un rato. */
    private CacheControl sinVersion() {
        return CacheControl.maxAge(props.frescura())
                .cachePublic()
                .staleWhileRevalidate(Duration.ofMinutes(5))
                .staleIfError(Duration.ofDays(1));
    }

    /** La URL lleva la versión: su contenido no cambia nunca. */
    private static CacheControl conVersion() {
        return CacheControl.maxAge(Duration.ofDays(365)).cachePublic().immutable();
    }
}
