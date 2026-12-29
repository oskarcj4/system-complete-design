package lab.twitter;

import static org.assertj.core.api.Assertions.assertThat;

import java.time.Duration;
import java.util.ArrayList;
import java.util.List;

import org.junit.jupiter.api.Test;
import org.springframework.data.redis.connection.stream.Consumer;
import org.springframework.data.redis.connection.stream.ReadOffset;
import org.springframework.data.redis.connection.stream.StreamOffset;

class FanoutTest extends IntegrationTest {

    @Test
    void loQueUnWorkerMuertoDejoSinConfirmarLoTerminaOtroSinDuplicar() throws InterruptedException {
        long ana = user("ana");
        List<Long> followers = new ArrayList<>();
        for (int i = 0; i < 4; i++) {
            long follower = user("s" + i);
            follows.follow(follower, ana);
            bodies(follower);
            followers.add(follower);
        }
        var tweet = tweets.publish(ana, "hola");
        relay.relayOnce();
        // Un worker que lee la entrada, escribe una sola timeline y muere: nunca manda el XACK.
        redis.opsForStream().read(Consumer.from("fanout", "muerto"),
                StreamOffset.create("fanout", ReadOffset.lastConsumed()));
        redis.opsForZSet().add("tl:" + followers.getFirst(),
                String.format("%019d", Long.parseLong(tweet.id())), 0);

        Thread.sleep(Duration.ofMillis(300));

        assertThat(consumer.reapOnce()).isOne();
        for (long follower : followers) {
            assertThat(bodies(follower)).containsExactly("hola");
            assertThat(redis.opsForZSet().size("tl:" + follower)).isEqualTo(2);
        }
        assertThat(redis.opsForStream().pending("fanout", "fanout").getTotalPendingMessages()).isZero();
    }

    @Test
    void elFanOutNoCreaTimelinesDeQuienNoLee() {
        long ana = user("ana");
        long dormido = user("dormido");
        follows.follow(dormido, ana);

        tweets.publish(ana, "hola");
        drain();

        assertThat(redis.hasKey("tl:" + dormido)).isFalse();
        assertThat(bodies(dormido)).containsExactly("hola");
    }
}
