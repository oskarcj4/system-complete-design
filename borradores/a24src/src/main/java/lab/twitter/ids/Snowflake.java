package lab.twitter.ids;

import java.util.function.LongSupplier;

/**
 * Ids de 64 bits: 41 de milisegundos desde la época, 10 de id de worker y 12 de secuencia.
 * Esta es la versión tradicional, con un monitor: un hilo por vez.
 */
public class Snowflake implements IdGenerator {

    /** 4 de noviembre de 2010 en milisegundos Unix, la época que usó Twitter. */
    public static final long EPOCH = 1_288_834_974_657L;
    static final int SEQUENCE_BITS = 12;
    static final int WORKER_BITS = 10;
    static final long MAX_SEQUENCE = (1L << SEQUENCE_BITS) - 1;

    private final long workerId;
    private final LongSupplier clock;
    private final long maxBackwardsMs;

    private long lastMs;
    private long sequence;

    public Snowflake(long workerId, LongSupplier clock, long maxBackwardsMs, long notBefore) {
        if (workerId < 0 || workerId >= (1L << WORKER_BITS)) {
            throw new IllegalArgumentException("id de worker fuera de rango: " + workerId);
        }
        this.workerId = workerId;
        this.clock = clock;
        this.maxBackwardsMs = maxBackwardsMs;
        // El dueño anterior de este id de worker llegó hasta notBefore: no se emite en ese tiempo ni antes.
        this.lastMs = notBefore;
        this.sequence = MAX_SEQUENCE;
    }

    @Override
    public synchronized long next() {
        long now = clock.getAsLong();
        if (now < lastMs) {
            long behind = lastMs - now;
            if (behind > maxBackwardsMs) {
                throw new ClockBackwardsException(behind);
            }
            now = waitUntil(lastMs);
        }
        if (now == lastMs) {
            sequence = (sequence + 1) & MAX_SEQUENCE;
            if (sequence == 0) {
                // 4096 ids en este milisegundo: esperar al siguiente.
                now = waitUntil(lastMs + 1);
            }
        } else {
            sequence = 0;
        }
        lastMs = now;
        return compose(now, workerId, sequence);
    }

    @Override
    public synchronized long lastMs() {
        return lastMs;
    }

    private long waitUntil(long target) {
        long now = clock.getAsLong();
        while (now < target) {
            Thread.onSpinWait();
            now = clock.getAsLong();
        }
        return now;
    }

    static long compose(long ms, long workerId, long sequence) {
        return ((ms - EPOCH) << (WORKER_BITS + SEQUENCE_BITS)) | (workerId << SEQUENCE_BITS) | sequence;
    }

    public static long millisOf(long id) {
        return (id >>> (WORKER_BITS + SEQUENCE_BITS)) + EPOCH;
    }

    public static long workerOf(long id) {
        return (id >>> SEQUENCE_BITS) & ((1L << WORKER_BITS) - 1);
    }

    public static long sequenceOf(long id) {
        return id & MAX_SEQUENCE;
    }
}
