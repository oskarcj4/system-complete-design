package lab.twitter.ids;

import java.util.function.LongSupplier;

/** Qué generador usar. Hay una implementación por versión, y app.snowflake.lock-free elige. */
public interface IdGeneratorFactory {

    IdGenerator create(long workerId, LongSupplier clock, long maxBackwardsMs, long notBefore);
}
