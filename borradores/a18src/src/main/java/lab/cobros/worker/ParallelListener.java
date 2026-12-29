package lab.cobros.worker;

import java.util.List;
import java.util.Objects;

import org.apache.kafka.clients.consumer.ConsumerRecord;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.context.annotation.Profile;
import org.springframework.kafka.annotation.KafkaListener;
import org.springframework.kafka.support.Acknowledgment;
import org.springframework.stereotype.Component;

import lab.cobros.CobrosProps;
import lab.cobros.Topics;

/** Recibe el lote de un poll, reparte por cliente y confirma cuando terminaron todos. */
@Component
@Profile("worker")
@ConditionalOnProperty(name = "cobros.parallel", havingValue = "true")
class ParallelListener {

    private final RecordHandler handler;
    private final KeyedExecutor executor;

    ParallelListener(RecordHandler handler, CobrosProps props) {
        this.handler = handler;
        this.executor = new KeyedExecutor(props.concurrency());
    }

    @KafkaListener(id = "cobranza", topics = Topics.CHARGES, batch = "true")
    void on(List<ConsumerRecord<String, String>> records, Acknowledgment ack) {
        executor.runAll(records, record -> Objects.toString(record.key()), handler::handle);
        ack.acknowledge();
    }
}
