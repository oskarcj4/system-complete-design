package lab.pasarela.worker;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Profile;

import lab.pasarela.provider.Provider;

@Configuration
@Profile("worker")
public class LookupConfig {

    @Bean
    Lookup lookup(Provider provider) {
        return new SequentialLookup(provider);
    }
}
