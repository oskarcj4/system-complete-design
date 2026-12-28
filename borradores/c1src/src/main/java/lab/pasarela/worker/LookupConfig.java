package lab.pasarela.worker;

import java.time.Duration;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Profile;

import lab.pasarela.PasarelaProps;
import lab.pasarela.provider.Provider;

@Configuration
@Profile("worker")
public class LookupConfig {

    @Bean
    Lookup lookup(Provider provider, PasarelaProps props) {
        int parallelism = props.reconciliation().parallelism();
        return parallelism > 1
                ? new ParallelLookup(provider, parallelism, Duration.ofMinutes(2))
                : new SequentialLookup(provider);
    }
}
