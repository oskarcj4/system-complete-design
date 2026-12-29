package lab.twitter.ids;

/** Lo que comparten la versión con monitor y la versión sin locks. */
public interface IdGenerator {

    long next();

    /** El último milisegundo usado: se guarda junto al lease. */
    long lastMs();
}
