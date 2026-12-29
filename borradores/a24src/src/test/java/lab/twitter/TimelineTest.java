package lab.twitter;

import static org.assertj.core.api.Assertions.assertThat;

import org.junit.jupiter.api.Test;

import lab.twitter.tweets.Tweet;

class TimelineTest extends IntegrationTest {

    @Test
    void unTweetLlegaAlSeguidorDespuesDelFanOut() {
        long ana = user("ana");
        long beto = user("beto");
        follows.follow(beto, ana);
        assertThat(bodies(beto)).isEmpty();

        tweets.publish(ana, "hola");

        assertThat(bodies(ana)).containsExactly("hola");
        assertThat(bodies(beto)).isEmpty();
        drain();
        assertThat(bodies(beto)).containsExactly("hola");
    }

    @Test
    void loBorradoYLoDeQuienDejeDeSeguirNoVuelve() {
        long ana = user("ana");
        long caro = user("caro");
        long beto = user("beto");
        follows.follow(beto, ana);
        follows.follow(beto, caro);
        bodies(beto);
        Tweet borrado = tweets.publish(ana, "me arrepiento");
        tweets.publish(ana, "de ana");
        tweets.publish(caro, "de caro");
        drain();

        tweets.delete(Long.parseLong(borrado.id()), ana);
        follows.unfollow(beto, caro);

        assertThat(bodies(beto)).containsExactly("de ana");
    }

    @Test
    void laCuentaFamosaNoReparteYSeMezclaAlLeer() {
        long famosa = user("famosa");
        long beto = user("beto");
        follows.follow(beto, famosa);
        for (int i = 0; i < 4; i++) {
            follows.follow(user("fan" + i), famosa);
        }
        bodies(beto);

        tweets.publish(famosa, "a todos");

        assertThat(jdbc.sql("SELECT count(*) FROM fanout_outbox").query(Long.class).single()).isZero();
        assertThat(redis.opsForZSet().size("tl:" + beto)).isOne();
        assertThat(bodies(beto)).containsExactly("a todos");
    }

    @Test
    void siRedisPierdeLaTimelineSeReconstruyeDeLaBase() {
        long ana = user("ana");
        long beto = user("beto");
        follows.follow(beto, ana);
        tweets.publish(ana, "uno");
        tweets.publish(ana, "dos");
        drain();
        bodies(beto);

        redis.delete("tl:" + beto);

        assertThat(bodies(beto)).containsExactly("dos", "uno");
        assertThat(redis.hasKey("tl:" + beto)).isTrue();
    }

    @Test
    void laPaginaSiguienteEmpiezaDebajoDelUltimoId() {
        long ana = user("ana");
        for (int i = 1; i <= 5; i++) {
            tweets.publish(ana, "n" + i);
        }

        var first = timelines.page(ana, Long.MAX_VALUE, 2);
        var second = timelines.page(ana, Long.parseLong(first.getLast().id()), 2);

        assertThat(first).extracting(Tweet::body).containsExactly("n5", "n4");
        assertThat(second).extracting(Tweet::body).containsExactly("n3", "n2");
    }
}
