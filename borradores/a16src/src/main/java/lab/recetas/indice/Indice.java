package lab.recetas.indice;

import java.io.IOException;
import java.util.List;
import java.util.Map;
import lab.recetas.receta.Receta;

/** A dónde escriben el relay y el relleno. Es una interfaz para poder probar las fallas. */
public interface Indice {

    /**
     * Escribe cada receta en cada índice. Devuelve las que fallaron, con su error.
     * Lanza IOException si no pudo ni hablar con el servidor.
     */
    Map<Long, String> escribir(List<String> indices, List<Receta> recetas) throws IOException;
}
