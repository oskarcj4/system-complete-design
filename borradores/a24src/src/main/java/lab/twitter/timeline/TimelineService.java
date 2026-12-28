package lab.twitter.timeline;

import java.time.Duration;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.NavigableMap;
import java.util.TreeMap;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.stereotype.Service;

import lab.twitter.AppProps;
import lab.twitter.tweets.Tweet;
import lab.twitter.tweets.TweetRepository;

/** Leer: la timeline de Redis, mezclada con los tweets de las cuentas famosas que sigue. */
@Service
public class TimelineService {

    private static final Logger log = LoggerFactory.getLogger(TimelineService.class);

    private final Timelines timelines;
    private final TweetRepository tweets;
    private final StringRedisTemplate redis;
    private final int maxEntries;

    public TimelineService(Timelines timelines, TweetRepository tweets, StringRedisTemplate redis, AppProps props) {
        this.timelines = timelines;
        this.tweets = tweets;
        this.redis = redis;
        this.maxEntries = props.timeline().maxEntries();
    }

    public List<Tweet> page(long me, long before, int limit) {
        List<Tweet> pushed = timelines.isReady(me) || rebuild(me)
                ? fromRedis(me, before, limit)
                // Otra request la está reconstruyendo: esta lee de la base, sin escribir.
                : tweets.visible(me, tweets.recentForTimeline(me, maxEntries).stream()
                        .filter(id -> id < before).limit(limit).toList());

        NavigableMap<Long, Tweet> merged = new TreeMap<>(Comparator.reverseOrder());
        pushed.forEach(t -> merged.put(Long.parseLong(t.id()), t));
        // Una cuenta que se hizo famosa tiene tweets viejos en las dos fuentes: el mapa los junta.
        tweets.fromCelebrities(me, before, limit).forEach(t -> merged.put(Long.parseLong(t.id()), t));
        return merged.values().stream().limit(limit).toList();
    }

    /** Pide lotes hasta juntar limit tweets visibles: los borrados y los filtrados dejan huecos. */
    private List<Tweet> fromRedis(long me, long before, int limit) {
        List<Tweet> found = new ArrayList<>();
        long cursor = before;
        while (found.size() < limit) {
            List<Long> ids = timelines.read(me, cursor, limit);
            if (ids.isEmpty()) {
                break;
            }
            found.addAll(tweets.visible(me, ids));
            cursor = ids.getLast();
        }
        timelines.touch(me);
        return found;
    }

    /** Fan-out en lectura, una sola vez. El lock evita que dos requests hagan el mismo trabajo. */
    public boolean rebuild(long me) {
        String lock = "tllock:" + me;
        if (!Boolean.TRUE.equals(redis.opsForValue().setIfAbsent(lock, "1", Duration.ofSeconds(10)))) {
            return false;
        }
        try {
            // Primero se abre y después se consulta: lo que se publique en medio entra por el fan-out.
            timelines.open(me);
            List<Long> ids = tweets.recentForTimeline(me, maxEntries);
            timelines.push(List.of(me), ids);
            timelines.markReady(me);
            log.info("Reconstruí la timeline de {} con {} tweets", me, ids.size());
            return true;
        } finally {
            redis.delete(lock);
        }
    }
}
