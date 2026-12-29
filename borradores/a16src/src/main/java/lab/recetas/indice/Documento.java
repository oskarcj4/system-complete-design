package lab.recetas.indice;

import java.util.List;
import lab.recetas.receta.Receta;

/** Lo que se guarda en Elasticsearch. La version no va dentro: viaja como metadato del documento. */
public record Documento(long id, String titulo, List<String> ingredientes, String pasos, String dieta,
                        int minutos, int valoraciones, boolean borrada) {

    public static Documento de(Receta r) {
        return new Documento(r.id(), r.titulo(), r.ingredientes(), r.pasos(), r.dieta(),
                r.minutos(), r.valoraciones(), r.borrada());
    }
}
