package lab.recetas.admin;

/** Copia todas las recetas de PostgreSQL a un índice nuevo. Devuelve cuántas escribió. */
public interface Relleno {
    long rellenar(String indice) throws Exception;
}
