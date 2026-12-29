package lab.twitter.ids;

import java.util.function.LongSupplier;

import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Component;

@Component
@ConditionalOnProperty(name = "app.snowflake.lock-free", havingValue = "false", matchIfMissing = true)
public class SynchronizedFactory implements IdGeneratorFactory {

    @Override
    public IdGenerator create(long workerId, LongSupplier clock, long maxBackwardsMs, long notBefore) {
        return new Snowflake(workerId, clock, maxBackwardsMs, notBefore);
    }
}
