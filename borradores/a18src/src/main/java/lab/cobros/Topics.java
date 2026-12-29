package lab.cobros;

import org.apache.kafka.clients.admin.NewTopic;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.kafka.config.TopicBuilder;

/** Los cuatro topics. KafkaAdmin crea al arrancar los que falten; no borra ni achica nada. */
@Configuration
public class Topics {

    public static final String CHARGES = "cobros";
    public static final String RETRY_FIRST = "cobros.reintento.1";
    public static final String RETRY_SECOND = "cobros.reintento.2";
    public static final String DLQ = "cobros.dlq";

    @Bean
    NewTopic charges(CobrosProps props) {
        return TopicBuilder.name(CHARGES).partitions(props.partitions()).replicas(1).build();
    }

    @Bean
    NewTopic retryFirst(CobrosProps props) {
        return TopicBuilder.name(RETRY_FIRST).partitions(props.partitions()).replicas(1).build();
    }

    @Bean
    NewTopic retrySecond(CobrosProps props) {
        return TopicBuilder.name(RETRY_SECOND).partitions(props.partitions()).replicas(1).build();
    }

    @Bean
    NewTopic dlq() {
        return TopicBuilder.name(DLQ).partitions(1).replicas(1).build();
    }
}
