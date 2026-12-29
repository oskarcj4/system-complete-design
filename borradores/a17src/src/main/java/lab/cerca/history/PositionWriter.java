package lab.cerca.history;

/** El buffer entre el PUT y PostgreSQL. */
public interface PositionWriter {

    /** false si el buffer está lleno: la posición no se guarda en el historial. */
    boolean offer(Position position);

    /** Escribe ya todo lo que hay en el buffer, en el hilo que llama. */
    void flushNow();

    Stats stats();

    record Stats(long accepted, long written, long rejected, long discarded, long failedBatches, int pending) {

        Stats plus(Stats o) {
            return new Stats(accepted + o.accepted, written + o.written, rejected + o.rejected,
                    discarded + o.discarded, failedBatches + o.failedBatches, pending + o.pending);
        }
    }
}
