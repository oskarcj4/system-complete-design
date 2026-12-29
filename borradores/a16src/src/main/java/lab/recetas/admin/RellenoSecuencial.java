package lab.recetas.admin;

import java.util.List;
import java.util.Map;
import lab.recetas.indice.Indice;
import lab.recetas.receta.Receta;
import lab.recetas.receta.Recetas;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Component;

/** Un tramo detrás de otro, avanzando por id. */
@Component
@ConditionalOnProperty(name = "lab.reindex.paralelo", havingValue = "false", matchIfMissing = true)
public class RellenoSecuencial implements Relleno {

    private final Recetas recetas;
    private final Indice indice;
    private final int lote;

    public RellenoSecuencial(Recetas recetas, Indice indice, @Value("${lab.reindex.lote}") int lote) {
        this.recetas = recetas;
        this.indice = indice;
        this.lote = lote;
    }

    @Override
    public long rellenar(String destino) throws Exception {
        long desde = 0;
        long hasta = recetas.mayorId();   // las posteriores ya las escribe el relay
        long total = 0;
        while (true) {
            List<Receta> tramo = recetas.tramo(desde, hasta, lote);
            if (tramo.isEmpty()) {
                return total;
            }
            Map<Long, String> fallas = indice.escribir(List.of(destino), tramo);
            if (!fallas.isEmpty()) {
                // Un índice incompleto no se activa: se aborta entero.
                throw new IllegalStateException("el índice rechazó documentos: " + fallas);
            }
            total += tramo.size();
            desde = tramo.getLast().id();
        }
    }
}
