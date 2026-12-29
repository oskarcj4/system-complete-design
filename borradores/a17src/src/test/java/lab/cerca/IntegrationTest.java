package lab.cerca;

import java.util.List;

import lab.cerca.history.PositionWriter;
import org.junit.jupiter.api.BeforeEach;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.context.annotation.Import;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.test.web.servlet.MockMvc;

// background=false: nadie escribe solo. sweep-every=1h: el barrido lo llama cada prueba.
@SpringBootTest(properties = {"app.history.background=false", "app.drivers.sweep-every=1h"})
@AutoConfigureMockMvc
@Import(TestcontainersConfig.class)
public abstract class IntegrationTest {

    @Autowired protected MockMvc mvc;
    @Autowired protected JdbcClient jdbc;
    @Autowired protected StringRedisTemplate redisTemplate;
    @Autowired protected MutableClock clock;
    @Autowired protected PositionWriter writer;

    @BeforeEach
    void clean() {
        writer.flushNow();
        jdbc.sql("TRUNCATE places, driver_last, driver_history").update();
        redisTemplate.delete(List.of("drivers:geo", "drivers:seen"));
        clock.reset();
    }

    protected long count(String table) {
        return jdbc.sql("SELECT count(*) FROM " + table).query(Long.class).single();
    }
}
