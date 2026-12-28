package lab.cobros;

import java.util.concurrent.ExecutionException;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;

import org.apache.kafka.clients.producer.ProducerRecord;
import org.springframework.kafka.core.KafkaTemplate;
import org.springframework.stereotype.Component;

/** Publica y espera la confirmación: nadie sigue como si el mensaje estuviera escrito sin saberlo. */
@Component
public class Publisher {

    private final KafkaTemplate<String, String> kafka;

    public Publisher(KafkaTemplate<String, String> kafka) {
        this.kafka = kafka;
    }

    public void send(ProducerRecord<String, String> record) {
        try {
            kafka.send(record).get(25, TimeUnit.SECONDS);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new IllegalStateException("interrumpido al publicar", e);
        } catch (ExecutionException | TimeoutException e) {
            throw new IllegalStateException("Kafka no confirmó el mensaje en " + record.topic(), e);
        }
    }

    public void send(String topic, String key, String value) {
        send(new ProducerRecord<>(topic, key, value));
    }
}
