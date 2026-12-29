package lab.docs.session;

import java.util.UUID;
import java.util.concurrent.Executors;

import lab.docs.DocsProps;
import lab.docs.ws.SocketHub;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.data.redis.connection.RedisConnectionFactory;
import org.springframework.data.redis.listener.ChannelTopic;
import org.springframework.data.redis.listener.PatternTopic;
import org.springframework.data.redis.listener.RedisMessageListenerContainer;
import tools.jackson.databind.json.JsonMapper;

@Configuration
class BusConfig {

    private static final Logger log = LoggerFactory.getLogger(BusConfig.class);

    @Bean
    RedisMessageListenerContainer busListener(RedisConnectionFactory redis, Router router, SocketHub hub,
                                              JsonMapper json, DocsProps props) {
        var container = new RedisMessageListenerContainer();
        container.setConnectionFactory(redis);
        // Un solo hilo entrega los mensajes en el orden en que llegan. El ejecutor por defecto abre un hilo
        // por mensaje y la revisión 8 podría salir antes que la 7.
        container.setTaskExecutor(Executors.newSingleThreadExecutor());
        container.addMessageListener((message, pattern) -> {
            try {
                router.route(json.readValue(message.getBody(), OpRequest.class));
            } catch (RuntimeException e) {
                log.warn("cambio sin procesar: {}", e.toString());
            }
        }, new ChannelTopic("node:" + props.nodeId()));
        container.addMessageListener((message, pattern) -> {
            String channel = new String(message.getChannel());
            hub.deliver(UUID.fromString(channel.substring("doc:".length())), json.readTree(message.getBody()));
        }, new PatternTopic("doc:*"));
        return container;
    }
}
