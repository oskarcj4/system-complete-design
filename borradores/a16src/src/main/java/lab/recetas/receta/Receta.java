package lab.recetas.receta;

import java.util.List;

/** Una fila de la tabla recetas. La version la pone la base y viaja hasta Elasticsearch. */
public record Receta(long id, String titulo, List<String> ingredientes, String pasos, String dieta,
                     int minutos, int valoraciones, long version, boolean borrada) {
}
