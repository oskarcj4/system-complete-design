package lab.docs.session;

import java.util.Set;
import java.util.UUID;

/** Los documentos de los que este proceso es dueño. Hay dos implementaciones: con candado y con actores. */
public interface Owners {

    void submit(OpRequest request);

    /** Suelta lo que hubiera en memoria: la próxima vez se vuelve a tomar la época y a cargar. */
    void forget(UUID doc);

    Set<UUID> held();
}
