package lab.pasarela.config;

import org.springframework.jdbc.core.simple.JdbcClient;

/** La conexión a la réplica. separate=false cuando no hay réplica configurada: se lee del primario. */
public record ReplicaDb(JdbcClient jdbc, boolean separate) {
}
