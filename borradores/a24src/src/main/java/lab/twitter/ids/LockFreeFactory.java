package lab.twitter.ids;

import java.util.function.LongSupplier;

import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Component;

@Component
@ConditionalOnProperty(name = "app.snowflake.lock-free", havingValue = "true")
public class LockFreeFactory implements IdGeneratorFactory {

    @Override
    public IdGenerator create(long workerId, LongSupplier clock, long maxBackwardsMs, long notBefore) {
        return new AtomicSnowflake(workerId, clock, maxBackwardsMs, notBefore);
    }
}
