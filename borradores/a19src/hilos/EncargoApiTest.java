package lab.encargos;

import static org.assertj.core.api.Assertions.assertThat;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.time.Instant;

import org.junit.jupiter.api.Test;

import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.web.server.LocalServerPort;
import org.springframework.context.annotation.Import;

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
@Import(TestcontainersConfig.class)
class EncargoApiTest {

    @LocalServerPort
    int puerto;

    private final HttpClient http = HttpClient.newHttpClient();

    private HttpResponse<String> pedir(String metodo, String ruta, String json) throws Exception {
        var cuerpo = json == null ? HttpRequest.BodyPublishers.noBody()
                : HttpRequest.BodyPublishers.ofString(json);
        var request = HttpRequest.newBuilder(URI.create("http://localhost:" + puerto + ruta))
                .header("Content-Type", "application/json")
                .method(metodo, cuerpo)
                .build();
        return http.send(request, HttpResponse.BodyHandlers.ofString());
    }

    @Test
    void aceptaUnEncargoYLoTermina() throws Exception {
        var aceptado = pedir("POST", "/api/encargos", "{\"duracionMs\": 20}");
        assertThat(aceptado.statusCode()).isEqualTo(202);
        String donde = aceptado.headers().firstValue("Location").orElseThrow();

        var limite = Instant.now().plus(Duration.ofSeconds(10));
        var cuerpo = pedir("GET", donde, null).body();
        while (!cuerpo.contains("\"estado\":\"hecho\"") && Instant.now().isBefore(limite)) {
            Thread.sleep(50);
            cuerpo = pedir("GET", donde, null).body();
        }
        assertThat(cuerpo).contains("\"estado\":\"hecho\"");
    }

    @Test
    void rechazaUnaDuracionFueraDeRango() throws Exception {
        assertThat(pedir("POST", "/api/encargos", "{\"duracionMs\": 0}").statusCode()).isEqualTo(400);
        assertThat(pedir("POST", "/api/encargos", "{\"duracionMs\": 10001}").statusCode()).isEqualTo(400);
    }

    @Test
    void unEncargoQueNoExisteEs404() throws Exception {
        assertThat(pedir("GET", "/api/encargos/999999", null).statusCode()).isEqualTo(404);
    }

    @Test
    void diceSuVersionYEstaListo() throws Exception {
        assertThat(pedir("GET", "/api/version", null).body()).contains("\"commit\":\"local\"");
        assertThat(pedir("GET", "/actuator/health/readiness", null).statusCode()).isEqualTo(200);
    }
}
