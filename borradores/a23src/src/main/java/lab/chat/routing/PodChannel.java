package lab.chat.routing;

import java.nio.charset.StandardCharsets;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.data.redis.connection.RedisConnectionFactory;
import org.springframework.data.redis.listener.ChannelTopic;
import org.springframework.data.redis.listener.RedisMessageListenerContainer;

import tools.jackson.databind.json.JsonMapper;

import lab.chat.AppProps;

/** Cada pod escucha un solo canal, el suyo: pod:{nombre}. */
@Configuration
public class PodChannel {

    @Bean
    RedisMessageListenerContainer podListener(RedisConnectionFactory factory, Router router, JsonMapper json,
            AppProps props) {
        var container = new RedisMessageListenerContainer();
        container.setConnectionFactory(factory);
        container.addMessageListener((message, pattern) -> router.apply(
                json.readValue(new String(message.getBody(), StandardCharsets.UTF_8), Envelope.class)),
                new ChannelTopic(Router.channel(props.pod())));
        return container;
    }
}
