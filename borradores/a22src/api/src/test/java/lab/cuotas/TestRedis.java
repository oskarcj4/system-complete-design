package lab.cuotas;

import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.boot.testcontainers.service.connection.ServiceConnection;
import org.springframework.context.annotation.Bean;
import org.testcontainers.containers.GenericContainer;

/** Un Redis de verdad: los scripts Lua no se pueden probar con un doble. */
@TestConfiguration(proxyBeanMethods = false)
public class TestRedis {

  @Bean
  @ServiceConnection(name = "redis")
  GenericContainer<?> redis() {
    return new GenericContainer<>("redis:8.12.2-alpine").withExposedPorts(6379);
  }
}
