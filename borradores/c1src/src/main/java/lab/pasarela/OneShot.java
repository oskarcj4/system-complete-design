package lab.pasarela;

import org.springframework.boot.CommandLineRunner;
import org.springframework.boot.SpringApplication;
import org.springframework.context.ApplicationContext;
import org.springframework.context.annotation.Profile;
import org.springframework.stereotype.Component;

/** El perfil migrate hace su trabajo (Flyway corre al levantar el contexto) y termina con código 0. */
@Component
@Profile("migrate")
public class OneShot implements CommandLineRunner {

    private final ApplicationContext context;

    public OneShot(ApplicationContext context) {
        this.context = context;
    }

    @Override
    public void run(String... args) {
        System.exit(SpringApplication.exit(context, () -> 0));
    }
}
