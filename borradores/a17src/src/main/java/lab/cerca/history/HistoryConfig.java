package lab.cerca.history;

import lab.cerca.AppProps;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

@Configuration(proxyBeanMethods = false)
class HistoryConfig {

    @Bean
    @ConditionalOnProperty(name = "app.history.writer", havingValue = "single", matchIfMissing = true)
    BatchWriter batchWriter(PositionStore store, AppProps props) {
        AppProps.History h = props.history();
        return new BatchWriter(store, h.capacity(), h.batchSize(), h.flushEvery(), h.background(),
                Thread.ofPlatform().name("history-writer").factory());
    }

    @Bean
    @ConditionalOnProperty(name = "app.history.writer", havingValue = "parallel")
    ParallelBatchWriter parallelBatchWriter(PositionStore store, AppProps props) {
        return new ParallelBatchWriter(store, props.history());
    }
}
