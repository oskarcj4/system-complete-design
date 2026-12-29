package lab.cobros.worker;

import java.nio.charset.StandardCharsets;
import java.time.Duration;

import org.apache.kafka.clients.consumer.ConsumerRecord;
import org.apache.kafka.clients.producer.ProducerRecord;
import org.apache.kafka.common.header.Header;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.context.annotation.Profile;
import org.springframework.stereotype.Component;

import lab.cobros.CobrosProps;
import lab.cobros.Publisher;
import lab.cobros.Topics;

/** A dónde va lo que falló: primer reintento, segundo reintento o DLQ. */
@Component
@Profile("worker")
public class Router {

    static final String ATTEMPT = "intento";
    static final String NOT_BEFORE = "no-antes-de";
    static final String ERROR = "error";
    static final String ORIGIN = "origen";

    private static final Logger log = LoggerFactory.getLogger(Router.class);

    private final Publisher publisher;
    private final CobrosProps props;

    public Router(Publisher publisher, CobrosProps props) {
        this.publisher = publisher;
        this.props = props;
    }

    public void retry(ConsumerRecord<String, String> record, String error) {
        int attempt = (int) number(record, ATTEMPT, 1);
        if (attempt == 1) {
            later(record, Topics.RETRY_FIRST, attempt + 1, props.retryFirst(), error);
        } else if (attempt == 2) {
            later(record, Topics.RETRY_SECOND, attempt + 1, props.retrySecond(), error);
        } else {
            toDlq(record, error);
        }
    }

    public void toDlq(ConsumerRecord<String, String> record, String error) {
        ProducerRecord<String, String> dead = new ProducerRecord<>(Topics.DLQ, record.key(), record.value());
        header(dead, ERROR, error);
        header(dead, ATTEMPT, Long.toString(number(record, ATTEMPT, 1)));
        header(dead, ORIGIN, record.topic() + "-" + record.partition() + "@" + record.offset());
        publisher.send(dead);
        log.warn("a la DLQ: clave={} {}", record.key(), error);
    }

    private void later(ConsumerRecord<String, String> record, String topic, int attempt, Duration delay,
                       String error) {
        ProducerRecord<String, String> next = new ProducerRecord<>(topic, record.key(), record.value());
        header(next, ATTEMPT, Integer.toString(attempt));
        header(next, NOT_BEFORE, Long.toString(System.currentTimeMillis() + delay.toMillis()));
        header(next, ERROR, error);
        publisher.send(next);
        log.warn("reintento {} en {} s: clave={} {}", attempt, delay.toSeconds(), record.key(), error);
    }

    static long number(ConsumerRecord<?, ?> record, String name, long fallback) {
        Header header = record.headers().lastHeader(name);
        return header == null ? fallback : Long.parseLong(new String(header.value(), StandardCharsets.UTF_8));
    }

    private static void header(ProducerRecord<?, ?> record, String name, String value) {
        record.headers().add(name, String.valueOf(value).getBytes(StandardCharsets.UTF_8));
    }
}
