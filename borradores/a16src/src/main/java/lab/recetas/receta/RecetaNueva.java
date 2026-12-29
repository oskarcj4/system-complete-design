package lab.recetas.receta;

import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotEmpty;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;
import java.util.List;

/** Lo que manda el cliente al crear o reemplazar una receta. */
public record RecetaNueva(
        @NotBlank @Size(min = 3, max = 120) String titulo,
        @NotEmpty @Size(max = 60) List<@NotBlank @Size(max = 120) String> ingredientes,
        @NotBlank @Size(max = 10_000) String pasos,
        @NotBlank @Pattern(regexp = "omnivora|vegetariana|vegana") String dieta,
        @Min(1) @Max(1440) int minutos) {
}
