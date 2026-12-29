package lab.pedidos.files;

import java.io.IOException;
import java.io.InputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.util.regex.Pattern;

import org.springframework.context.annotation.Profile;
import org.springframework.http.CacheControl;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import lab.pedidos.AppProps;
import lab.pedidos.web.ApiError;

/** El almacén de fotos (perfil files). No conoce usuarios: solo cree en la firma. */
@RestController
@Profile("files")
public class FilesController {

    /** Solo nombres que la api genera. Así una clave como ../../etc/passwd no llega al disco. */
    private static final Pattern KEY = Pattern.compile("dish-[0-9]+-[0-9a-f]{8}[.]jpg");

    private final SignedUrls urls;
    private final AppProps props;

    public FilesController(SignedUrls urls, AppProps props) {
        this.urls = urls;
        this.props = props;
    }

    @PutMapping("/files/{key}")
    ResponseEntity<Void> put(@PathVariable String key, @RequestParam long exp, @RequestParam String sig,
                             InputStream body) throws IOException {
        check("PUT", key, exp, sig);
        byte[] bytes = body.readNBytes(props.files().maxBytes() + 1);
        if (bytes.length > props.files().maxBytes()) {
            throw new ApiError(HttpStatus.CONTENT_TOO_LARGE, "too_large", "La foto pasa el tamaño máximo");
        }
        // Un JPEG empieza con FF D8 FF: la extensión no prueba nada.
        if (bytes.length < 3 || bytes[0] != (byte) 0xFF || bytes[1] != (byte) 0xD8 || bytes[2] != (byte) 0xFF) {
            throw ApiError.badRequest("No es un JPEG");
        }
        Path root = Path.of(props.files().root());
        Files.createDirectories(root);
        // Primero a un temporal y después se renombra: nadie lee una foto a medio escribir.
        Path tmp = Files.createTempFile(root, "up-", ".tmp");
        Files.write(tmp, bytes);
        Files.move(tmp, root.resolve(key), StandardCopyOption.ATOMIC_MOVE);
        return ResponseEntity.status(HttpStatus.CREATED).build();
    }

    @GetMapping("/files/{key}")
    ResponseEntity<byte[]> get(@PathVariable String key, @RequestParam long exp, @RequestParam String sig)
            throws IOException {
        check("GET", key, exp, sig);
        Path file = Path.of(props.files().root()).resolve(key);
        if (!Files.exists(file)) {
            throw ApiError.notFound("La foto");
        }
        return ResponseEntity.ok().contentType(MediaType.IMAGE_JPEG)
                .header("X-Content-Type-Options", "nosniff")
                .cacheControl(CacheControl.maxAge(props.files().readTtl()).cachePrivate())
                .body(Files.readAllBytes(file));
    }

    private void check(String method, String key, long exp, String sig) {
        if (!KEY.matcher(key).matches() || !urls.valid(method, key, exp, sig)) {
            throw new ApiError(HttpStatus.FORBIDDEN, "bad_signature", "La firma no vale o ya venció");
        }
    }
}
