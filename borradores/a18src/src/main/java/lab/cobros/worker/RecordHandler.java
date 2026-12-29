package lab.cobros.worker;

import org.apache.kafka.clients.consumer.ConsumerRecord;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.context.annotation.Profile;
import org.springframework.dao.DataAccessException;
import org.springframework.stereotype.Component;
import org.springframework.transaction.TransactionException;

import lab.cobros.CobrosProps;
import lab.cobros.Event;
import lab.cobros.EventCodec;

/**
 * Todo lo que se hace con un mensaje, menos confirmar su offset. Cuando vuelve sin excepción, el mensaje
 * quedó resuelto: aplicado, descartado por repetido o copiado a otro topic.
 */
@Component
@Profile("worker")
public class RecordHandler {

    static final String CONSUMER = "cobranza";

    private static final Logger log = LoggerFactory.getLogger(RecordHandler.class);

    private final EventCodec codec;
    private final Processor processor;
    private final Router router;
    private final CobrosProps props;

    public RecordHandler(EventCodec codec, Processor processor, Router router, CobrosProps props) {
        this.codec = codec;
        this.processor = processor;
        this.router = router;
        this.props = props;
    }

    public void handle(ConsumerRecord<String, String> record) {
        Event event;
        try {
            event = codec.read(record.value());
        } catch (EventCodec.InvalidEventException e) {
            if ("block".equals(props.poison())) {
                throw e;   // el experimento: la partición se queda en este mensaje
            }
            router.toDlq(record, e.getMessage());
            return;
        }
        try {
            Processor.Result result = processor.process(CONSUMER, event);
            log.info("{} {} v{} en {}-{}@{}", result, event.eventId(), event.version(),
                    record.topic(), record.partition(), record.offset());
            if (result == Processor.Result.APPLIED && event.eventId().equals(props.crashOn())) {
                log.error("CRASH_ON: muero después del commit y antes de confirmar el offset");
                Runtime.getRuntime().halt(137);
            }
        } catch (DataAccessException | TransactionException e) {
            throw e;   // sin base no hay nada que hacer con el siguiente: se espera acá
        } catch (RuntimeException e) {
            router.retry(record, e.getMessage());
        }
    }
}
