package lab.banco;

import org.junit.jupiter.api.BeforeEach;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.http.MediaType;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.web.servlet.assertj.MockMvcTester;
import org.springframework.test.web.servlet.assertj.MvcTestResult;

/** La base de las pruebas: la aplicación entera contra el Ollama falso, con un plazo de 2 segundos. */
@SpringBootTest(properties = "banco.plazo=2s")
@AutoConfigureMockMvc
abstract class BancoTest {

    static final OllamaFalso ollama = new OllamaFalso();

    @Autowired
    MockMvcTester mvc;

    @DynamicPropertySource
    static void propiedades(DynamicPropertyRegistry registro) {
        registro.add("spring.ai.ollama.base-url", ollama::url);
    }

    @BeforeEach
    void limpiar() {
        ollama.reiniciar();
    }

    MvcTestResult post(String ruta, String json) {
        return mvc.post().uri(ruta).contentType(MediaType.APPLICATION_JSON).content(json).exchange();
    }

    static String pedido(String extra) {
        return "{\"modelo\":\"qwen2.5:0.5b-instruct-q4_K_M\",\"prompt\":\"¿Qué es una cola?\",\"maxTokens\":32"
                + extra + "}";
    }
}
