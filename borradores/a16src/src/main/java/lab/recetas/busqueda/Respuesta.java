package lab.recetas.busqueda;

import java.util.List;

/** motor dice quién respondió; degradado es true si se pidió "auto" y Elasticsearch no pudo. */
public record Respuesta(String motor, boolean degradado, List<Acierto> resultados) {
}
