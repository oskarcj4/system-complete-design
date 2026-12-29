package lab.pedidos.tracking;

import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Map;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Profile;
import org.springframework.data.redis.connection.RedisConnectionFactory;
import org.springframework.data.redis.listener.PatternTopic;
import org.springframework.data.redis.listener.RedisMessageListenerContainer;
import org.springframework.http.HttpStatus;
import org.springframework.http.server.ServerHttpRequest;
import org.springframework.http.server.ServerHttpResponse;
import org.springframework.web.socket.WebSocketHandler;
import org.springframework.web.socket.config.annotation.EnableWebSocket;
import org.springframework.web.socket.config.annotation.WebSocketConfigurer;
import org.springframework.web.socket.config.annotation.WebSocketHandlerRegistry;
import org.springframework.web.socket.server.HandshakeInterceptor;
import org.springframework.web.util.UriComponentsBuilder;

import lab.pedidos.AppProps;

@Configuration
@Profile("api")
@EnableWebSocket
public class WebSocketConfig implements WebSocketConfigurer {

    private final TrackingHandler handler;
    private final WsTickets tickets;
    private final AppProps props;

    public WebSocketConfig(TrackingHandler handler, WsTickets tickets, AppProps props) {
        this.handler = handler;
        this.tickets = tickets;
        this.props = props;
    }

    @Override
    public void registerWebSocketHandlers(WebSocketHandlerRegistry registry) {
        registry.addHandler(handler, "/ws")
                .addInterceptors(new TicketInterceptor())
                // Un WebSocket no pasa por CORS: el Origin se comprueba aquí.
                .setAllowedOrigins(props.publicUrl());
    }

    class TicketInterceptor implements HandshakeInterceptor {
        @Override
        public boolean beforeHandshake(ServerHttpRequest request, ServerHttpResponse response,
                                       WebSocketHandler wsHandler, Map<String, Object> attributes) {
            String ticket = UriComponentsBuilder.fromUri(request.getURI()).build()
                    .getQueryParams().getFirst("ticket");
            var orderId = ticket == null ? java.util.Optional.<Long>empty() : tickets.redeem(ticket);
            if (orderId.isEmpty()) {
                response.setStatusCode(HttpStatus.UNAUTHORIZED);
                return false;
            }
            attributes.put(TrackingHandler.ORDER_ID, orderId.get());
            return true;
        }

        @Override
        public void afterHandshake(ServerHttpRequest request, ServerHttpResponse response,
                                   WebSocketHandler wsHandler, Exception exception) {
            // Nada que hacer.
        }
    }

    /** El puente: de Redis Pub/Sub a las sesiones de esta réplica. */
    @Bean
    RedisMessageListenerContainer orderChannels(RedisConnectionFactory redis) {
        RedisMessageListenerContainer container = new RedisMessageListenerContainer();
        container.setConnectionFactory(redis);
        container.addMessageListener((message, pattern) -> {
            String channel = new String(message.getChannel(), StandardCharsets.UTF_8);
            long orderId = Long.parseLong(channel.substring(Publisher.CHANNEL.length()));
            handler.deliver(orderId, new String(message.getBody(), StandardCharsets.UTF_8));
        }, List.of(new PatternTopic(Publisher.CHANNEL + "*")));
        return container;
    }
}
