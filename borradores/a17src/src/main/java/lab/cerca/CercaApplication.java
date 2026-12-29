package lab.cerca;

import java.time.Clock;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.context.properties.ConfigurationPropertiesScan;
import org.springframework.context.annotation.Bean;
import org.springframework.scheduling.annotation.EnableScheduling;

@SpringBootApplication
@ConfigurationPropertiesScan
@EnableScheduling
public class CercaApplication {

    public static void main(String[] args) {
        SpringApplication.run(CercaApplication.class, args);
    }

    // Todo el tiempo sale de aquí: las pruebas lo cambian por un reloj que se adelanta a mano.
    @Bean
    Clock clock() {
        return Clock.systemUTC();
    }
}
