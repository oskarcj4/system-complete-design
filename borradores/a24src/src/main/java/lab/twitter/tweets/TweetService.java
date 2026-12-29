package lab.twitter.tweets;

import java.util.List;

import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Service;
import org.springframework.transaction.support.TransactionTemplate;

import lab.twitter.ids.Ids;
import lab.twitter.timeline.Timelines;

@Service
public class TweetService {

    private final JdbcClient jdbc;
    private final TransactionTemplate tx;
    private final TweetRepository tweets;
    private final Timelines timelines;
    private final Ids ids;

    public TweetService(JdbcClient jdbc, TransactionTemplate tx, TweetRepository tweets, Timelines timelines,
            Ids ids) {
        this.jdbc = jdbc;
        this.tx = tx;
        this.tweets = tweets;
        this.timelines = timelines;
        this.ids = ids;
    }

    public Tweet publish(long authorId, String body) {
        boolean celebrity = jdbc.sql("SELECT celebrity FROM users WHERE id = ?").param(authorId)
                .query(Boolean.class).optional()
                .orElseThrow(() -> new NotFoundException("el usuario " + authorId));
        long id = ids.next();
        tx.executeWithoutResult(status -> {
            tweets.insert(id, authorId, body);
            if (!celebrity) {
                // El pedido de fan-out, en el mismo commit que el tweet. Una cuenta famosa no reparte.
                jdbc.sql("INSERT INTO fanout_outbox (tweet_id, author_id) VALUES (?, ?)")
                        .params(id, authorId).update();
            }
        });
        // Ver tu propio tweet no espera al worker.
        timelines.push(List.of(authorId), List.of(id));
        return new Tweet(Long.toString(id), Long.toString(authorId), body, 0);
    }

    public void delete(long id, long authorId) {
        if (!tweets.delete(id, authorId)) {
            throw new NotFoundException("el tweet " + id);
        }
    }

    public Tweet get(long id) {
        return tweets.find(id).orElseThrow(() -> new NotFoundException("el tweet " + id));
    }
}
