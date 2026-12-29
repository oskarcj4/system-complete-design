package lab.twitter.fanout;

import java.util.List;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.core.NestedExceptionUtils;
import org.springframework.dao.DataAccessException;
import org.springframework.data.domain.Range;
import org.springframework.data.redis.connection.RedisStreamCommands.XClaimOptions;
import org.springframework.data.redis.connection.stream.Consumer;
import org.springframework.data.redis.connection.stream.MapRecord;
import org.springframework.data.redis.connection.stream.PendingMessage;
import org.springframework.data.redis.connection.stream.ReadOffset;
import org.springframework.data.redis.connection.stream.StreamOffset;
import org.springframework.data.redis.connection.stream.StreamReadOptions;
import org.springframework.data.redis.core.StreamOperations;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.stereotype.Component;

import lab.twitter.AppProps;

/** El grupo de consumo del stream: leer, repartir y recién entonces confirmar. */
@Component
public class FanoutConsumer {

    private static final Logger log = LoggerFactory.getLogger(FanoutConsumer.class);

    private final StreamOperations<String, String, String> streams;
    private final Fanout fanout;
    private final AppProps.Fanout config;
    private final String name = System.getenv().getOrDefault("HOSTNAME", "local");

    public FanoutConsumer(StringRedisTemplate redis, Fanout fanout, AppProps props) {
        this.streams = redis.opsForStream();
        this.fanout = fanout;
        this.config = props.fanout();
    }

    /** XGROUP CREATE fanout fanout 0 MKSTREAM. Si ya existe, Redis contesta BUSYGROUP y no pasa nada. */
    public void ensureGroup() {
        try {
            streams.createGroup(config.stream(), ReadOffset.from("0"), config.group());
        } catch (DataAccessException e) {
            if (!String.valueOf(NestedExceptionUtils.getMostSpecificCause(e).getMessage()).contains("BUSYGROUP")) {
                throw e;
            }
        }
    }

    /** Lee una entrada nueva, esperando como mucho block. Devuelve cuántas leyó. */
    public int pollOnce() {
        List<MapRecord<String, String, String>> records = streams.read(
                Consumer.from(config.group(), name),
                StreamReadOptions.empty().count(1).block(config.block()),
                StreamOffset.create(config.stream(), ReadOffset.lastConsumed()));
        if (records == null) {
            return 0;
        }
        records.forEach(this::process);
        return records.size();
    }

    /** Reclama lo que quedó sin confirmar más de claim-idle: su worker murió o su intento falló. */
    public int reapOnce() {
        int claimed = 0;
        for (PendingMessage pending : streams.pending(config.stream(), config.group(), Range.unbounded(), 10,
                config.claimIdle())) {
            List<MapRecord<String, String, String>> records = streams.claim(config.stream(), config.group(), name,
                    XClaimOptions.minIdle(config.claimIdle()).ids(pending.getId()));
            if (!records.isEmpty()) {
                log.info("Reclamé {} de {}", pending.getIdAsString(), pending.getConsumerName());
                process(records.getFirst());
                claimed++;
            }
        }
        return claimed;
    }

    private void process(MapRecord<String, String, String> record) {
        fanout.fanOut(Long.parseLong(record.getValue().get("tweetId")),
                Long.parseLong(record.getValue().get("authorId")));
        // Solo si fanOut no lanzó: una entrada a medias se queda pendiente.
        streams.acknowledge(config.stream(), config.group(), record.getId());
    }
}
