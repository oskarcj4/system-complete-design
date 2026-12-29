package lab.cobros.worker;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Profile;
import org.springframework.kafka.listener.CommonErrorHandler;
import org.springframework.kafka.listener.DefaultErrorHandler;
import org.springframework.util.backoff.FixedBackOff;

@Configuration
@Profile("worker")
class ErrorHandlingConfig {

    /**
     * El handler por defecto de Spring Kafka reintenta 9 veces y después salta el mensaje, con solo un log.
     * Este no salta nunca: lo que se puede apartar ya lo aparta RecordHandler.
     */
    @Bean
    CommonErrorHandler errorHandler() {
        return new DefaultErrorHandler(new FixedBackOff(1000L, FixedBackOff.UNLIMITED_ATTEMPTS));
    }
}
