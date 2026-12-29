package lab.banco.generacion;

import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;

/**
 * Una generación a medir. keepAlive es opcional: "0s" descarga el modelo al terminar.
 * sinCache, si es true (lo normal), pone un identificador único al principio para que el motor no reuse nada.
 */
public record Pedido(
        @NotBlank @Pattern(regexp = "[a-zA-Z0-9._:/-]{1,100}") String modelo,
        @NotBlank @Size(max = 20_000) String prompt,
        @Min(1) @Max(512) int maxTokens,
        @Pattern(regexp = "-1|\\d{1,4}[smh]") String keepAlive,
        Boolean sinCache) {

    public boolean evitarCache() {
        return sinCache == null || sinCache;
    }
}
