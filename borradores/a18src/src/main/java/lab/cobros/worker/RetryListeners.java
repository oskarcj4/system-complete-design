package lab.cobros.worker;

import java.time.Duration;

import org.apache.kafka.clients.consumer.ConsumerRecord;
import org.springframework.context.annotation.Profile;
import org.springframework.kafka.annotation.KafkaListener;
import org.springframework.kafka.support.Acknowledgment;
import org.springframework.stereotype.Component;

import lab.cobros.Topics;

/** Un grupo por topic de reintento. Si el primer mensaje todavía no toca, se espera sin confirmarlo. */
@Component
@Profile("worker")
class RetryListeners {

    private final RecordHandler handler;

    RetryListeners(RecordHandler handler) {
        this.handler = handler;
    }

    @KafkaListener(id = "cobranza-reintento-1", topics = Topics.RETRY_FIRST)
    void first(ConsumerRecord<String, String> record, Acknowledgment ack) {
        whenDue(record, ack);
    }

    @KafkaListener(id = "cobranza-reintento-2", topics = Topics.RETRY_SECOND)
    void second(ConsumerRecord<String, String> record, Acknowledgment ack) {
        whenDue(record, ack);
    }

    private void whenDue(ConsumerRecord<String, String> record, Acknowledgment ack) {
        long wait = Router.number(record, Router.NOT_BEFORE, 0) - System.currentTimeMillis();
        if (wait > 0) {
            ack.nack(Duration.ofMillis(wait));   // pausa este listener y sigue llamando a poll()
            return;
        }
        handler.handle(record);
        ack.acknowledge();
    }
}
