package lab.banco.banco;

import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;

/** La misma generación, repetida. */
public record Corrida(
        @NotBlank @Pattern(regexp = "[a-zA-Z0-9._:/-]{1,100}") String modelo,
        @NotBlank @Size(max = 20_000) String prompt,
        @Min(1) @Max(512) int maxTokens,
        @Min(1) @Max(50) int repeticiones,
        Boolean sinCache) {
}
