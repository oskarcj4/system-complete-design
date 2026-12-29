package lab.docs.snapshot;

import java.util.Optional;

/** Dónde se guardan las fotos del documento. Una carpeta para el laboratorio o un bucket de R2. */
public interface SnapshotStore {

    void put(String key, byte[] bytes);

    /** Vacío si el objeto no está. */
    Optional<byte[]> get(String key);
}
