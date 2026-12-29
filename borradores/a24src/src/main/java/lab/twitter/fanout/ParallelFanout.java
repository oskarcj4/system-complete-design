package lab.twitter.fanout;

import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Semaphore;
import java.util.concurrent.TimeUnit;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.autoconfigure.condition.ConditionalOnExpression;
import org.springframework.stereotype.Component;

import lab.twitter.AppProps;
import lab.twitter.CrashPoints;
import lab.twitter.timeline.Timelines;

/**
 * Las páginas se leen en orden, porque cada una empieza donde terminó la anterior, y se escriben en Redis
 * a la vez. El semáforo limita cuántas hay en vuelo, así que la lista de seguidores no se junta en memoria.
 */
@Component
@ConditionalOnExpression("${app.fanout.parallelism:1} > 1")
public class ParallelFanout implements Fanout {

    private static final Logger log = LoggerFactory.getLogger(ParallelFanout.class);

    private final FollowerPages followers;
    private final Timelines timelines;
    private final int parallelism;

    public ParallelFanout(FollowerPages followers, Timelines timelines, AppProps props) {
        this.followers = followers;
        this.timelines = timelines;
        this.parallelism = props.fanout().parallelism();
    }

    @Override
    public void fanOut(long tweetId, long authorId) {
        if (followers.deleted(tweetId)) {
            return;
        }
        Semaphore inFlight = new Semaphore(parallelism);
        List<CompletableFuture<Void>> pages = new ArrayList<>();
        try (ExecutorService executor = Executors.newVirtualThreadPerTaskExecutor()) {
            long last = 0;
            for (int page = 1;; page++) {
                List<Long> ids = followers.after(authorId, last);
                if (ids.isEmpty()) {
                    break;
                }
                CrashPoints.haltIfAsked("fanout-pagina-" + page);
                inFlight.acquireUninterruptibly();
                pages.add(CompletableFuture.runAsync(() -> {
                    try {
                        timelines.push(ids, List.of(tweetId));
                    } finally {
                        inFlight.release();
                    }
                }, executor));
                last = ids.getLast();
            }
            // join lanza si alguna página falló: entonces no hay XACK y el tweet entero se repite.
            CompletableFuture.allOf(pages.toArray(CompletableFuture[]::new))
                    .orTimeout(30, TimeUnit.SECONDS)
                    .join();
        }
        log.info("Tweet {} repartido en {} páginas", tweetId, pages.size());
    }
}
