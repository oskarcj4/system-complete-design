package lab.twitter.ids;

import java.util.concurrent.atomic.AtomicLong;
import java.util.function.LongSupplier;

/**
 * Snowflake sin locks. El último milisegundo y la secuencia viajan juntos en un solo long,
 * y compareAndSet los cambia a la vez: si otro hilo se adelantó, se vuelve a intentar.
 */
public class AtomicSnowflake implements IdGenerator {

    private final long workerId;
    private final LongSupplier clock;
    private final long maxBackwardsMs;
    private final AtomicLong state;

    public AtomicSnowflake(long workerId, LongSupplier clock, long maxBackwardsMs, long notBefore) {
        this.workerId = workerId;
        this.clock = clock;
        this.maxBackwardsMs = maxBackwardsMs;
        this.state = new AtomicLong((notBefore << Snowflake.SEQUENCE_BITS) | Snowflake.MAX_SEQUENCE);
    }

    @Override
    public long next() {
        while (true) {
            long previous = state.get();
            long lastMs = previous >>> Snowflake.SEQUENCE_BITS;
            long now = clock.getAsLong();
            if (now < lastMs) {
                if (lastMs - now > maxBackwardsMs) {
                    throw new ClockBackwardsException(lastMs - now);
                }
                Thread.onSpinWait();
                continue;
            }
            long sequence = 0;
            if (now == lastMs) {
                sequence = (previous & Snowflake.MAX_SEQUENCE) + 1;
                if (sequence > Snowflake.MAX_SEQUENCE) {
                    // Milisegundo lleno: esperar al siguiente.
                    Thread.onSpinWait();
                    continue;
                }
            }
            if (state.compareAndSet(previous, (now << Snowflake.SEQUENCE_BITS) | sequence)) {
                return Snowflake.compose(now, workerId, sequence);
            }
        }
    }

    @Override
    public long lastMs() {
        return state.get() >>> Snowflake.SEQUENCE_BITS;
    }
}
