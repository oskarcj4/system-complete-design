package lab.cuotas;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.scheduling.annotation.EnableScheduling;

@SpringBootApplication
@EnableScheduling
@EnableConfigurationProperties(Props.class)
public class CuotasApplication {
  public static void main(String[] args) {
    SpringApplication.run(CuotasApplication.class, args);
  }
}
