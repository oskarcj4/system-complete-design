package lab.cobros.worker;

import org.apache.kafka.clients.consumer.ConsumerRecord;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.context.annotation.Profile;
import org.springframework.kafka.annotation.KafkaListener;
import org.springframework.kafka.support.Acknowledgment;
import org.springframework.stereotype.Component;

import lab.cobros.Topics;

/** Un mensaje por vez y el offset confirmado después de cada uno. */
@Component
@Profile("worker")
@ConditionalOnProperty(name = "cobros.parallel", havingValue = "false", matchIfMissing = true)
class SequentialListener {

    private final RecordHandler handler;

    SequentialListener(RecordHandler handler) {
        this.handler = handler;
    }

    @KafkaListener(id = "cobranza", topics = Topics.CHARGES)
    void on(ConsumerRecord<String, String> record, Acknowledgment ack) {
        handler.handle(record);
        ack.acknowledge();
    }
}
