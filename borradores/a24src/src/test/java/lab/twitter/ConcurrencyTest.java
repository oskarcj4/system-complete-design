package lab.twitter;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.ArrayList;
import java.util.List;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import java.util.function.IntConsumer;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

import lab.twitter.counters.CounterFlusher;
import lab.twitter.counters.Likes;
import lab.twitter.fanout.FollowerPages;
import lab.twitter.fanout.ParallelFanout;
import lab.twitter.ids.AtomicSnowflake;
import lab.twitter.ids.IdGenerator;
import lab.twitter.ids.Snowflake;
import lab.twitter.timeline.Timelines;

/** N hilos esperan la misma largada y actúan a la vez. El plazo de get convierte un deadlock en un fallo. */
class ConcurrencyTest extends IntegrationTest {

    @Autowired
    private Likes likes;
    @Autowired
    private CounterFlusher flusher;
    @Autowired
    private FollowerPages pages;
    @Autowired
    private Timelines store;
    @Autowired
    private AppProps props;

    private static void together(int threads, IntConsumer action) throws Exception {
        CountDownLatch start = new CountDownLatch(1);
        try (ExecutorService executor = Executors.newVirtualThreadPerTaskExecutor()) {
            List<Future<?>> running = new ArrayList<>();
            for (int i = 0; i < threads; i++) {
                int n = i;
                running.add(executor.submit(() -> {
                    start.await();
                    action.accept(n);
                    return null;
                }));
            }
            start.countDown();
            for (Future<?> future : running) {
                future.get(20, TimeUnit.SECONDS);
            }
        }
    }

    @Test
    void conMonitorNoSeRepiteNingunId() throws Exception {
        assertNoDuplicates(new Snowflake(1, System::currentTimeMillis, 5, 0));
    }

    @Test
    void sinLocksNoSeRepiteNingunId() throws Exception {
        assertNoDuplicates(new AtomicSnowflake(1, System::currentTimeMillis, 5, 0));
    }

    private static void assertNoDuplicates(IdGenerator ids) throws Exception {
        Set<Long> seen = ConcurrentHashMap.newKeySet();
        together(16, n -> {
            for (int i = 0; i < 5_000; i++) {
                seen.add(ids.next());
            }
        });
        assertThat(seen).hasSize(16 * 5_000);
    }

    @Test
    void veinteSeguidoresALaVezDejanElContadorExacto() throws Exception {
        long ana = user("ana");
        List<Long> fans = new ArrayList<>();
        for (int i = 0; i < 20; i++) {
            fans.add(user("fan" + i));
        }

        // Cada fan sigue dos veces: la repetida no suma.
        together(40, n -> follows.follow(fans.get(n % 20), ana));

        assertThat(jdbc.sql("SELECT followers_count FROM users WHERE id = ?").param(ana)
                .query(Integer.class).single()).isEqualTo(20);
    }

    @Test
    void dosVolcadosALaVezNoSumanDosVeces() throws Exception {
        long ana = user("ana");
        long first = Long.parseLong(tweets.publish(ana, "uno").id());
        long second = Long.parseLong(tweets.publish(ana, "dos").id());
        for (int i = 0; i < 10; i++) {
            long fan = user("fan" + i);
            likes.like(fan, first);
            likes.like(fan, second);
        }

        together(8, n -> flusher.flushOnce());

        assertThat(tweets.get(first).likes()).isEqualTo(10);
        assertThat(tweets.get(second).likes()).isEqualTo(10);
    }

    @Test
    void elFanOutEnParaleloEscribeLasMismasTimelines() {
        long ana = user("ana");
        List<Long> fans = new ArrayList<>();
        for (int i = 0; i < 4; i++) {
            long fan = user("fan" + i);
            follows.follow(fan, ana);
            bodies(fan);
            fans.add(fan);
        }
        long tweet = Long.parseLong(tweets.publish(ana, "hola").id());
        AppProps.Fanout f = props.fanout();
        AppProps parallel = new AppProps(props.background(), props.lab(), props.celebrityThreshold(),
                props.snowflake(), props.timeline(),
                new AppProps.Fanout(f.stream(), f.group(), f.pageSize(), 4, f.block(), f.claimIdle()),
                props.counters());

        new ParallelFanout(pages, store, parallel).fanOut(tweet, ana);

        for (long fan : fans) {
            assertThat(bodies(fan)).containsExactly("hola");
        }
    }
}
