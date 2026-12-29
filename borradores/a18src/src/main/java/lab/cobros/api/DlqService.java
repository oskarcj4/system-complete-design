package lab.cobros.api;

import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

import org.apache.kafka.clients.consumer.Consumer;
import org.apache.kafka.clients.consumer.ConsumerRecord;
import org.apache.kafka.clients.consumer.OffsetAndMetadata;
import org.apache.kafka.common.TopicPartition;
import org.apache.kafka.common.header.Header;
import org.springframework.context.annotation.Profile;
import org.springframework.kafka.core.ConsumerFactory;
import org.springframework.stereotype.Component;

import lab.cobros.Publisher;
import lab.cobros.Topics;

/**
 * En un log no se saca un mensaje de la DLQ: lo pendiente es lo que está después del offset confirmado
 * por el grupo dlq-replay, y reinyectar es copiarlo al topic principal y mover ese offset.
 */
@Component
@Profile("api")
public class DlqService {

    private static final TopicPartition PARTITION = new TopicPartition(Topics.DLQ, 0);

    private final ConsumerFactory<String, String> consumers;
    private final Publisher publisher;

    public DlqService(ConsumerFactory<String, String> consumers, Publisher publisher) {
        this.consumers = consumers;
        this.publisher = publisher;
    }

    public List<Map<String, Object>> pending() {
        try (Consumer<String, String> consumer = consumers.createConsumer("dlq-replay", "ver")) {
            List<Map<String, Object>> entries = new ArrayList<>();
            for (ConsumerRecord<String, String> record : read(consumer)) {
                Map<String, Object> entry = new LinkedHashMap<>();
                entry.put("offset", record.offset());
                entry.put("clave", record.key());
                entry.put("valor", record.value());
                for (Header header : record.headers()) {
                    entry.put(header.key(), new String(header.value(), StandardCharsets.UTF_8));
                }
                entries.add(entry);
            }
            return entries;
        }
    }

    /** Primero publica y después mueve el offset: si muere en el medio, se repite y el dedupe lo absorbe. */
    public synchronized int replay() {
        try (Consumer<String, String> consumer = consumers.createConsumer("dlq-replay", "mover")) {
            List<ConsumerRecord<String, String>> records = read(consumer);
            for (ConsumerRecord<String, String> record : records) {
                publisher.send(Topics.CHARGES, record.key(), record.value());
            }
            if (!records.isEmpty()) {
                long next = records.getLast().offset() + 1;
                consumer.commitSync(Map.of(PARTITION, new OffsetAndMetadata(next)));
            }
            return records.size();
        }
    }

    private List<ConsumerRecord<String, String>> read(Consumer<String, String> consumer) {
        Set<TopicPartition> partitions = Set.of(PARTITION);
        consumer.assign(partitions);
        OffsetAndMetadata committed = consumer.committed(partitions).get(PARTITION);
        if (committed == null) {
            consumer.seekToBeginning(partitions);
        } else {
            consumer.seek(PARTITION, committed.offset());
        }
        long end = consumer.endOffsets(partitions).get(PARTITION);
        List<ConsumerRecord<String, String>> records = new ArrayList<>();
        long deadline = System.nanoTime() + Duration.ofSeconds(10).toNanos();
        while (consumer.position(PARTITION) < end && System.nanoTime() < deadline) {
            consumer.poll(Duration.ofMillis(500)).forEach(records::add);
        }
        return records;
    }
}
