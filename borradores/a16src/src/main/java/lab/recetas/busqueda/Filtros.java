package lab.recetas.busqueda;

/** Lo que el usuario pide. dieta y maxMinutos pueden ser null. */
public record Filtros(String q, String dieta, Integer maxMinutos, int size) {
}
