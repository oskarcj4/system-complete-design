package lab.pedidos.tracking;

import java.io.IOException;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;

import org.springframework.context.annotation.Profile;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;
import org.springframework.web.socket.CloseStatus;
import org.springframework.web.socket.PingMessage;
import org.springframework.web.socket.TextMessage;
import org.springframework.web.socket.WebSocketMessage;
import org.springframework.web.socket.WebSocketSession;
import org.springframework.web.socket.handler.ConcurrentWebSocketSessionDecorator;
import org.springframework.web.socket.handler.TextWebSocketHandler;

import tools.jackson.databind.json.JsonMapper;

import lab.pedidos.AppProps;
import lab.pedidos.courier.Positions;
import lab.pedidos.order.Order;
import lab.pedidos.order.OrderService;

/** Las sesiones abiertas en esta réplica, agrupadas por pedido. */
@Component
@Profile("api")
public class TrackingHandler extends TextWebSocketHandler {

    static final String ORDER_ID = "orderId";

    private final Map<Long, Set<WebSocketSession>> byOrder = new ConcurrentHashMap<>();
    private final Map<String, WebSocketSession> wrapped = new ConcurrentHashMap<>();
    private final OrderService orders;
    private final Positions positions;
    private final JsonMapper json;
    private final AppProps props;

    public TrackingHandler(OrderService orders, Positions positions, JsonMapper json, AppProps props) {
        this.orders = orders;
        this.positions = positions;
        this.json = json;
        this.props = props;
    }

    @Override
    public void afterConnectionEstablished(WebSocketSession raw) {
        long orderId = (Long) raw.getAttributes().get(ORDER_ID);
        // Una sesión no admite dos escrituras a la vez; el envoltorio las pone en fila, con tope de tiempo y bytes.
        WebSocketSession session = new ConcurrentWebSocketSessionDecorator(raw, 5000, 64 * 1024);
        wrapped.put(raw.getId(), session);
        // Primero se suscribe y después se manda la foto: lo que cambie en medio llega igual.
        byOrder.compute(orderId, (id, set) -> {
            Set<WebSocketSession> s = set == null ? ConcurrentHashMap.newKeySet() : set;
            s.add(session);
            return s;
        });
        Order order = orders.find(orderId);
        send(session, json.writeValueAsString(new Snapshot("snapshot", order.status(), order.courierId(),
                order.version(), props.instance())));
        if (order.courierId() != null) {
            positions.of(order.courierId()).ifPresent(p -> send(session,
                    json.writeValueAsString(Map.of("type", "position", "lat", p.getY(), "lon", p.getX()))));
        }
    }

    record Snapshot(String type, String status, String courier, int version, String instance) {
    }

    @Override
    public void afterConnectionClosed(WebSocketSession raw, CloseStatus status) {
        long orderId = (Long) raw.getAttributes().get(ORDER_ID);
        WebSocketSession session = wrapped.remove(raw.getId());
        byOrder.computeIfPresent(orderId, (id, set) -> {
            set.remove(session);
            return set.isEmpty() ? null : set;
        });
    }

    /** Lo llama el puente de Redis: solo las sesiones de este pedido que estén en esta réplica. */
    public void deliver(long orderId, String payload) {
        byOrder.getOrDefault(orderId, Set.of()).forEach(s -> send(s, payload));
    }

    /** Un ping cada 20 s mantiene viva la conexión a través de Nginx y descubre las que murieron. */
    @Scheduled(fixedDelay = 20_000)
    void heartbeat() {
        byOrder.values().forEach(set -> set.forEach(s -> send(s, new PingMessage())));
    }

    private void send(WebSocketSession session, String payload) {
        send(session, new TextMessage(payload));
    }

    private void send(WebSocketSession session, WebSocketMessage<?> message) {
        try {
            if (session.isOpen()) {
                session.sendMessage(message);
            }
        } catch (IOException | IllegalStateException | org.springframework.web.socket.handler.SessionLimitExceededException broken) {
            try {
                // Cerrar avisa al navegador, que se reconecta y vuelve a pedir la foto.
                session.close(CloseStatus.SESSION_NOT_RELIABLE);
            } catch (IOException ignored) {
                // Ya estaba rota.
            }
        }
    }
}
