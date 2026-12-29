package lab.recetas.busqueda;

/** Un resultado. Los puntos solo sirven para ordenar dentro de un mismo motor: no se comparan entre motores. */
public record Acierto(long id, String titulo, String dieta, int minutos, double puntos, String fragmento) {
}
