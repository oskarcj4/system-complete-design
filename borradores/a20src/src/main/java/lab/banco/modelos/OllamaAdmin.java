package lab.banco.modelos;

import com.fasterxml.jackson.annotation.JsonProperty;
import java.util.List;
import java.util.Map;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;

/** Lo que no es generar: qué modelos hay en disco, cuáles están en memoria y cómo sacar uno. */
@Component
public class OllamaAdmin {

    private final RestClient http;

    public OllamaAdmin(RestClient.Builder builder, @Value("${spring.ai.ollama.base-url}") String base) {
        this.http = builder.baseUrl(base).build();
    }

    public record Detalle(@JsonProperty("quantization_level") String cuantizacion,
            @JsonProperty("parameter_size") String parametros) {
    }

    public record EnDisco(String name, long size, Detalle details) {
    }

    public record EnMemoria(String name, long size, @JsonProperty("expires_at") String venceEn,
            @JsonProperty("context_length") Integer contexto) {
    }

    private record Etiquetas(List<EnDisco> models) {
    }

    private record Procesos(List<EnMemoria> models) {
    }

    public List<EnDisco> enDisco() {
        return http.get().uri("/api/tags").retrieve().body(Etiquetas.class).models();
    }

    public List<EnMemoria> enMemoria() {
        return http.get().uri("/api/ps").retrieve().body(Procesos.class).models();
    }

    /** Una petición sin prompt y con keep_alive 0 descarga el modelo. */
    public void descargar(String modelo) {
        http.post().uri("/api/generate")
                .body(Map.of("model", modelo, "keep_alive", 0))
                .retrieve()
                .toBodilessEntity();
    }
}
