package lab.twitter;

import java.util.List;

import org.junit.jupiter.api.BeforeEach;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.context.annotation.Import;
import org.springframework.data.redis.connection.RedisConnection;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.test.context.ActiveProfiles;

import lab.twitter.fanout.FanoutConsumer;
import lab.twitter.fanout.OutboxRelay;
import lab.twitter.follows.FollowService;
import lab.twitter.timeline.TimelineService;
import lab.twitter.tweets.Tweet;
import lab.twitter.tweets.TweetService;

/**
 * Un PostgreSQL y un Redis para todas las pruebas, y nada corre solo (background=false): cada prueba llama
 * al relay y al consumidor cuando le toca. El umbral de cuenta famosa baja a 5 para no crear miles de cuentas.
 */
@SpringBootTest(properties = {"app.background=false", "app.celebrity-threshold=5", "app.fanout.page-size=2",
        "app.fanout.block=100ms", "app.fanout.claim-idle=200ms", "app.counters.quiet=0s"})
@ActiveProfiles({"api", "worker"})
@Import(TestcontainersConfig.class)
public abstract class IntegrationTest {

    @Autowired
    protected JdbcClient jdbc;
    @Autowired
    protected StringRedisTemplate redis;
    @Autowired
    protected TweetService tweets;
    @Autowired
    protected FollowService follows;
    @Autowired
    protected TimelineService timelines;
    @Autowired
    protected OutboxRelay relay;
    @Autowired
    protected FanoutConsumer consumer;

    @BeforeEach
    protected void cleanSlate() {
        // snowflake_workers no se toca: el id de worker de este proceso sigue alquilado.
        jdbc.sql("TRUNCATE users, follows, tweets, fanout_outbox, likes, tweet_counts, counter_batches CASCADE")
                .update();
        try (RedisConnection connection = redis.getConnectionFactory().getConnection()) {
            connection.serverCommands().flushAll();
        }
        consumer.ensureGroup();
    }

    /** Publica lo pendiente y reparte hasta que no quede nada nuevo en el stream. */
    protected void drain() {
        relay.relayOnce();
        while (consumer.pollOnce() > 0) {
            // otra entrada
        }
    }

    protected long user(String handle) {
        return follows.createUser(handle);
    }

    protected List<String> bodies(long userId) {
        return timelines.page(userId, Long.MAX_VALUE, 20).stream().map(Tweet::body).toList();
    }
}
