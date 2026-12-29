package lab.banco.banco;

import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;
import java.time.Duration;

/** La misma generación, repetida, con hasta "concurrencia" en vuelo y un plazo para la corrida entera. */
public record Corrida(
        @NotBlank @Pattern(regexp = "[a-zA-Z0-9._:/-]{1,100}") String modelo,
        @NotBlank @Size(max = 20_000) String prompt,
        @Min(1) @Max(512) int maxTokens,
        @Min(1) @Max(50) int repeticiones,
        @Min(1) @Max(16) Integer concurrencia,
        @Min(1) @Max(900) Integer plazoTotalS,
        Boolean sinCache) {

    public int enVuelo() {
        return concurrencia == null ? 1 : concurrencia;
    }

    public Duration plazoTotal() {
        return Duration.ofSeconds(plazoTotalS == null ? 600 : plazoTotalS);
    }
}
