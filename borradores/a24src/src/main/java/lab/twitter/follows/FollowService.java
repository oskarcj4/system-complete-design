package lab.twitter.follows;

import java.util.List;

import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Service;
import org.springframework.transaction.support.TransactionTemplate;

import lab.twitter.AppProps;
import lab.twitter.timeline.Timelines;
import lab.twitter.tweets.NotFoundException;
import lab.twitter.tweets.TweetRepository;

@Service
public class FollowService {

    private final JdbcClient jdbc;
    private final TransactionTemplate tx;
    private final TweetRepository tweets;
    private final Timelines timelines;
    private final int threshold;
    private final int maxEntries;

    public FollowService(JdbcClient jdbc, TransactionTemplate tx, TweetRepository tweets, Timelines timelines,
            AppProps props) {
        this.jdbc = jdbc;
        this.tx = tx;
        this.tweets = tweets;
        this.timelines = timelines;
        this.threshold = props.celebrityThreshold();
        this.maxEntries = props.timeline().maxEntries();
    }

    public long createUser(String handle) {
        return jdbc.sql("INSERT INTO users (handle) VALUES (?) RETURNING id").param(handle)
                .query(Long.class).single();
    }

    public void follow(long me, long target) {
        requireUser(me);
        requireUser(target);
        Boolean added = tx.execute(status -> {
            int rows = jdbc.sql("INSERT INTO follows (follower_id, followee_id) VALUES (?, ?) ON CONFLICT DO NOTHING")
                    .params(me, target).update();
            if (rows == 1) {
                jdbc.sql("""
                        UPDATE users SET followers_count = followers_count + 1,
                               celebrity = celebrity OR followers_count + 1 >= ?
                        WHERE id = ?""")
                        .params(threshold, target).update();
            }
            return rows == 1;
        });
        boolean celebrity = jdbc.sql("SELECT celebrity FROM users WHERE id = ?").param(target)
                .query(Boolean.class).single();
        if (Boolean.TRUE.equals(added) && !celebrity) {
            // Lo que ya había publicado entra a la timeline del seguidor nuevo.
            timelines.push(List.of(me), tweets.recentBy(target, 50));
        }
    }

    public void unfollow(long me, long target) {
        Boolean removed = tx.execute(status -> {
            int rows = jdbc.sql("DELETE FROM follows WHERE follower_id = ? AND followee_id = ?")
                    .params(me, target).update();
            if (rows == 1) {
                jdbc.sql("UPDATE users SET followers_count = followers_count - 1 WHERE id = ?")
                        .param(target).update();
            }
            return rows == 1;
        });
        if (Boolean.TRUE.equals(removed)) {
            // Limpieza, no garantía: si un fan-out en vuelo los vuelve a poner, la lectura los filtra.
            timelines.remove(me, tweets.recentBy(target, maxEntries));
        }
    }

    private void requireUser(long id) {
        if (jdbc.sql("SELECT count(*) FROM users WHERE id = ?").param(id).query(Long.class).single() == 0) {
            throw new NotFoundException("el usuario " + id);
        }
    }
}
