package lab.cdn;

import static org.assertj.core.api.Assertions.assertThat;

import java.io.IOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.test.context.SpringBootTest;

/** El contrato con la caché son las cabeceras: se prueban por HTTP, con un puerto real. */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT,
        properties = {"cdn.token=prueba", "cdn.latencia=0ms", "cdn.bug-privado=false"})
class CabecerasTest {

    private final HttpClient http = HttpClient.newHttpClient();

    @Value("${local.server.port}")
    int puerto;

    @Autowired
    Contadores contadores;

    @BeforeEach
    void limpiar() {
        contadores.reiniciar();
    }

    private HttpResponse<byte[]> pedir(String metodo, String ruta, String... cabeceras)
            throws IOException, InterruptedException {
        HttpRequest.Builder peticion = HttpRequest
                .newBuilder(URI.create("http://localhost:" + puerto + ruta))
                .method(metodo, HttpRequest.BodyPublishers.noBody());
        if (cabeceras.length > 0) {
            peticion.headers(cabeceras);
        }
        return http.send(peticion.build(), HttpResponse.BodyHandlers.ofByteArray());
    }

    private static String cabecera(HttpResponse<?> r, String nombre) {
        return r.headers().firstValue(nombre).orElse("");
    }

    @Test
    void laImagenDeclaraComoCachearse() throws Exception {
        var r = pedir("GET", "/img/1?w=320");

        assertThat(r.statusCode()).isEqualTo(200);
        assertThat(cabecera(r, "ETag")).isEqualTo("\"f1-v1-w320\"");
        assertThat(cabecera(r, "Cache-Control"))
                .contains("public", "max-age=60", "stale-while-revalidate=300", "stale-if-error=86400");
    }

    @Test
    void conElMismoEtagResponde304SinGenerar() throws Exception {
        var r = pedir("GET", "/img/1?w=320", "If-None-Match", "\"f1-v1-w320\"");

        assertThat(r.statusCode()).isEqualTo(304);
        assertThat(r.body()).isEmpty();
        assertThat(contadores.renders()).isZero();
    }

    @Test
    void laUrlConVersionEsInmutable() throws Exception {
        var r = pedir("GET", "/img/2?w=640&v=1");

        assertThat(cabecera(r, "Cache-Control")).contains("max-age=31536000", "immutable");
    }

    @Test
    void unAnchoFueraDeLaListaEsUn400() throws Exception {
        assertThat(pedir("GET", "/img/1?w=641").statusCode()).isEqualTo(400);
    }

    @Test
    void laCuentaNuncaSeComparte() throws Exception {
        var r = pedir("GET", "/privado/cuenta", "Cookie", "usuario=ana");

        assertThat(r.statusCode()).isEqualTo(200);
        assertThat(cabecera(r, "Cache-Control")).contains("private", "no-store").doesNotContain("public");
    }

    @Test
    void reemplazarSubeLaVersionYCambiaElEtag() throws Exception {
        var admin = pedir("POST", "/admin/fotos/3/reemplazar", "X-Token", "prueba");

        assertThat(admin.statusCode()).isEqualTo(200);
        assertThat(cabecera(pedir("GET", "/img/3?w=320"), "ETag")).isEqualTo("\"f3-v2-w320\"");
        assertThat(pedir("GET", "/img/3?w=320&v=1").statusCode()).isEqualTo(404);
    }

    @Test
    void sinTokenNoHayAdministracion() throws Exception {
        assertThat(pedir("POST", "/admin/fotos/1/reemplazar").statusCode()).isEqualTo(401);
    }
}
