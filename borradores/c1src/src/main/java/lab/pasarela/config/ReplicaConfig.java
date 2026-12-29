package lab.pasarela.config;

import javax.sql.DataSource;

import org.springframework.boot.jdbc.autoconfigure.DataSourceProperties;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Profile;
import org.springframework.jdbc.core.simple.JdbcClient;

import com.zaxxer.hikari.HikariDataSource;

import lab.pasarela.PasarelaProps;

@Configuration
@Profile("api")
public class ReplicaConfig {

    /**
     * El DataSource de la réplica no se publica como bean: si lo fuera, Spring Boot dejaría de crear el del
     * primario, y las transacciones podrían terminar en la base equivocada.
     */
    @Bean
    ReplicaDb replicaDb(PasarelaProps props, DataSourceProperties primary, DataSource primaryDataSource) {
        String url = props.replicaUrl();
        if (url == null || url.isBlank()) {
            return new ReplicaDb(JdbcClient.create(primaryDataSource), false);
        }
        HikariDataSource replica = new HikariDataSource();
        replica.setJdbcUrl(url);
        replica.setUsername(primary.getUsername());
        replica.setPassword(primary.getPassword());
        replica.setReadOnly(true);
        replica.setMaximumPoolSize(10);
        replica.setConnectionTimeout(1_000);      // si la réplica no responde, se pasa pronto al primario
        replica.setInitializationFailTimeout(-1); // la api arranca aunque la réplica esté caída
        return new ReplicaDb(JdbcClient.create(replica), true);
    }
}
