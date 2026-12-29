package lab.banco;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.regex.Pattern;
import org.junit.jupiter.api.Test;

class GeneracionTest extends BancoTest {

    @Test
    void convierteLasDuracionesDeOllamaEnLaMedicion() {
        var resultado = post("/api/generar", pedido(""));

        assertThat(resultado).hasStatusOk().bodyJson()
                .hasPathSatisfying("$.tokensPrompt", v -> v.assertThat().isEqualTo(20))
                .hasPathSatisfying("$.prefillMs", v -> v.assertThat().isEqualTo(200))
                .hasPathSatisfying("$.tokensSalida", v -> v.assertThat().isEqualTo(40))
                .hasPathSatisfying("$.decodeMs", v -> v.assertThat().isEqualTo(2000))
                // 40 tokens en 2 s
                .hasPathSatisfying("$.tokensPorSegundo", v -> v.assertThat().isEqualTo(20.0))
                .hasPathSatisfying("$.cargaMs", v -> v.assertThat().isEqualTo(300))
                .hasPathSatisfying("$.texto", v -> v.assertThat().isEqualTo("Una cola guarda mensajes."));
    }

    @Test
    void mandaLosLimitesYElKeepAlive() {
        post("/api/generar", pedido(",\"keepAlive\":\"0s\""));

        assertThat(ollama.pedidos).singleElement().asString()
                .contains("\"num_ctx\":4096", "\"num_predict\":32", "\"keep_alive\":\"0s\"", "\"stream\":true");
    }

    @Test
    void cadaGeneracionEmpiezaDistintoParaNoUsarElCache() {
        post("/api/generar", pedido(""));
        post("/api/generar", pedido(""));

        var sesion = Pattern.compile("Sesión [0-9a-f-]{36}");
        var primera = sesion.matcher(ollama.pedidos.get(0));
        var segunda = sesion.matcher(ollama.pedidos.get(1));
        assertThat(primera.find()).isTrue();
        assertThat(segunda.find()).isTrue();
        assertThat(primera.group()).isNotEqualTo(segunda.group());
    }

    @Test
    void conSinCacheFalseElPromptSeRepiteTalCual() {
        post("/api/generar", pedido(",\"sinCache\":false"));
        post("/api/generar", pedido(",\"sinCache\":false"));

        assertThat(ollama.pedidos.get(0)).isEqualTo(ollama.pedidos.get(1)).doesNotContain("Sesión");
    }

    @Test
    void rechazaMasTokensDeLoPermitidoSinLlamarAlMotor() {
        var resultado = post("/api/generar", "{\"modelo\":\"m\",\"prompt\":\"x\",\"maxTokens\":100000}");

        assertThat(resultado).hasStatus(400);
        assertThat(ollama.pedidos).isEmpty();
    }
}
