package lab.twitter.fanout;

import java.util.List;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.autoconfigure.condition.ConditionalOnExpression;
import org.springframework.stereotype.Component;

import lab.twitter.CrashPoints;
import lab.twitter.timeline.Timelines;

/** La versión tradicional: una página detrás de otra. */
@Component
@ConditionalOnExpression("${app.fanout.parallelism:1} <= 1")
public class SequentialFanout implements Fanout {

    private static final Logger log = LoggerFactory.getLogger(SequentialFanout.class);

    private final FollowerPages followers;
    private final Timelines timelines;

    public SequentialFanout(FollowerPages followers, Timelines timelines) {
        this.followers = followers;
        this.timelines = timelines;
    }

    @Override
    public void fanOut(long tweetId, long authorId) {
        if (followers.deleted(tweetId)) {
            return;
        }
        long last = 0;
        long written = 0;
        for (int page = 1;; page++) {
            List<Long> ids = followers.after(authorId, last);
            if (ids.isEmpty()) {
                break;
            }
            CrashPoints.haltIfAsked("fanout-pagina-" + page);
            written += timelines.push(ids, List.of(tweetId));
            last = ids.getLast();
        }
        log.info("Tweet {} repartido en {} timelines", tweetId, written);
    }
}
