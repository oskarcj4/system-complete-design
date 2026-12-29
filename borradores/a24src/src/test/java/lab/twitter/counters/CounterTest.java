package lab.twitter.counters;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.Map;
import java.util.TreeMap;
import java.util.UUID;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

import lab.twitter.IntegrationTest;

class CounterTest extends IntegrationTest {

    @Autowired
    private Likes likes;
    @Autowired
    private CounterFlusher flusher;

    private long tweetWithAuthor() {
        return Long.parseLong(tweets.publish(user("ana"), "hola").id());
    }

    private long shown(long tweet) {
        return tweets.get(tweet).likes();
    }

    @Test
    void elDobleLikeCuentaUnaVezYElNumeroSeAtrasaHastaElVolcado() {
        long tweet = tweetWithAuthor();
        long beto = user("beto");

        likes.like(beto, tweet);
        likes.like(beto, tweet);

        assertThat(shown(tweet)).isZero();
        flusher.flushOnce();
        assertThat(shown(tweet)).isOne();
    }

    @Test
    void unLoteAplicadoDosVecesSumaUna() {
        long tweet = tweetWithAuthor();
        UUID batch = UUID.randomUUID();
        TreeMap<Long, Long> deltas = new TreeMap<>(Map.of(tweet, 3L));

        assertThat(flusher.apply(batch, deltas)).isTrue();
        assertThat(flusher.apply(batch, deltas)).isFalse();
        assertThat(shown(tweet)).isEqualTo(3);
    }

    @Test
    void siRedisPierdeLoPendienteLaConciliacionLoRecupera() {
        long tweet = tweetWithAuthor();
        likes.like(user("beto"), tweet);
        likes.like(user("caro"), tweet);
        redis.delete(Likes.PENDING);
        flusher.flushOnce();
        assertThat(shown(tweet)).isZero();

        assertThat(flusher.reconcileOnce()).isOne();

        assertThat(shown(tweet)).isEqualTo(2);
    }

    @Test
    void laConciliacionNoTocaUnTweetConSumasSinVolcar() {
        long tweet = tweetWithAuthor();
        likes.like(user("beto"), tweet);

        assertThat(flusher.reconcileOnce()).isZero();
        flusher.flushOnce();

        assertThat(shown(tweet)).isOne();
    }
}
