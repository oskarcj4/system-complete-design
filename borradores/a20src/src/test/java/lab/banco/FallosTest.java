package lab.banco;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import org.junit.jupiter.api.Test;

class FallosTest extends BancoTest {

    @Test
    void laColaLlenaEsUn503ConRetryAfter() {
        ollama.guion = OllamaFalso.error(503, "server busy, please try again.  maximum pending requests exceeded");

        assertThat(post("/api/generar", pedido(""))).hasStatus(503).hasHeader("Retry-After", "5")
                .bodyJson().extractingPath("$.tipo").isEqualTo("COLA_LLENA");
    }

    @Test
    void laFaltaDeMemoriaSeDistingueDeLaCola() {
        ollama.guion = OllamaFalso.error(500, "model requires more system memory than is available");

        assertThat(post("/api/generar", pedido(""))).hasStatus(503).doesNotContainHeader("Retry-After")
                .bodyJson().extractingPath("$.tipo").isEqualTo("SIN_MEMORIA");
    }

    @Test
    void unModeloQueNoEstaEsUn404() {
        ollama.guion = OllamaFalso.error(404, "model not found");

        assertThat(post("/api/generar", pedido(""))).hasStatus(404)
                .bodyJson().extractingPath("$.tipo").isEqualTo("MODELO_NO_ESTA");
    }

    @Test
    void alVencerElPlazoResponde504() {
        var fin = new CountDownLatch(1);
        ollama.guion = intercambio -> fin.await(30, TimeUnit.SECONDS);
        try {
            assertThat(post("/api/generar", pedido(""))).hasStatus(504)
                    .bodyJson().extractingPath("$.tipo").isEqualTo("PLAZO");
        } finally {
            fin.countDown();
        }
    }

    @Test
    void unStreamCortadoNoCuentaComoRespuesta() {
        ollama.guion = intercambio -> {
            intercambio.sendResponseHeaders(200, 0);
            OllamaFalso.linea(intercambio.getResponseBody(), OllamaFalso.trozo("Una "));
        };

        assertThat(post("/api/generar", pedido(""))).hasStatus(502)
                .bodyJson().extractingPath("$.tipo").isEqualTo("MOTOR");
    }

    @Test
    void elBancoCuentaLosFallosYSigue() {
        ollama.guion = OllamaFalso.error(503, "server busy");

        assertThat(post("/api/banco", pedido(",\"repeticiones\":3"))).hasStatusOk().bodyJson()
                .hasPathSatisfying("$.terminadas", v -> v.assertThat().isEqualTo(0))
                .hasPathSatisfying("$.fallos.COLA_LLENA", v -> v.assertThat().isEqualTo(3));
    }
}
