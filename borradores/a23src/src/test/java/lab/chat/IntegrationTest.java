package lab.chat;

import java.util.function.BooleanSupplier;

import org.junit.jupiter.api.Assertions;
import org.junit.jupiter.api.BeforeEach;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.web.server.LocalServerPort;
import org.springframework.context.annotation.Import;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.jdbc.core.simple.JdbcClient;

/**
 * La base de las pruebas: la aplicación entera con un PostgreSQL y un Redis de verdad.
 * background=false: ni el heartbeat ni el reenvío corren solos. redeliver-after=0 para no esperar 5 s.
 */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT,
        properties = {"app.background=false", "app.redeliver-after=0s", "app.pod=prueba",
                "app.admission-per-second=1000", "app.drain-spread=0s"})
@Import(TestcontainersConfig.class)
public abstract class IntegrationTest {

    @LocalServerPort
    protected int port;
    @Autowired
    protected JdbcClient jdbc;
    @Autowired
    protected StringRedisTemplate redis;

    @BeforeEach
    void cleanSlate() {
        jdbc.sql("TRUNCATE messages, mailbox_counters").update();
        redis.execute(connection -> {
            connection.serverCommands().flushDb();
            return null;
        }, true);
    }

    protected long count(String sql) {
        return jdbc.sql(sql).query(Long.class).single();
    }

    /** Para lo que ocurre en otro hilo: reintenta hasta 5 s en lugar de dormir un tiempo fijo. */
    protected static void eventually(BooleanSupplier condition) throws InterruptedException {
        long deadline = System.nanoTime() + 5_000_000_000L;
        while (!condition.getAsBoolean()) {
            Assertions.assertTrue(System.nanoTime() < deadline, "no se cumplió en 5 s");
            Thread.sleep(20);
        }
    }
}
