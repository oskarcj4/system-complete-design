package lab.twitter.counters;

import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Service;

import lab.twitter.tweets.NotFoundException;

/** La fila de likes es la verdad. El número se acumula en Redis y se vuelca cada segundo. */
@Service
public class Likes {

    static final String PENDING = "likes:pending";

    private final JdbcClient jdbc;
    private final StringRedisTemplate redis;

    public Likes(JdbcClient jdbc, StringRedisTemplate redis) {
        this.jdbc = jdbc;
        this.redis = redis;
    }

    public void like(long userId, long tweetId) {
        int rows = jdbc.sql("""
                INSERT INTO likes (user_id, tweet_id)
                SELECT ?, id FROM tweets WHERE id = ? AND deleted_at IS NULL
                ON CONFLICT DO NOTHING""")
                .params(userId, tweetId).update();
        if (rows == 1) {
            count(tweetId, 1);
        } else if (jdbc.sql("SELECT count(*) FROM tweets WHERE id = ? AND deleted_at IS NULL").param(tweetId)
                .query(Long.class).single() == 0) {
            throw new NotFoundException("el tweet " + tweetId);
        }
    }

    public void unlike(long userId, long tweetId) {
        if (jdbc.sql("DELETE FROM likes WHERE user_id = ? AND tweet_id = ?").params(userId, tweetId).update() == 1) {
            count(tweetId, -1);
        }
    }

    // Entre el commit de la fila y este HINCRBY no hay transacción: lo que se pierda, lo arregla la conciliación.
    private void count(long tweetId, long delta) {
        redis.opsForHash().increment(PENDING, Long.toString(tweetId), delta);
    }
}
