package lab.docs.ws;

import java.io.IOException;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Component;
import org.springframework.web.socket.TextMessage;
import org.springframework.web.socket.WebSocketSession;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.json.JsonMapper;

/** Las pestañas conectadas a esta réplica, por documento. */
@Component
public class SocketHub {

    private static final Logger log = LoggerFactory.getLogger(SocketHub.class);

    private final Map<UUID, Map<String, WebSocketSession>> docs = new ConcurrentHashMap<>();
    private final JsonMapper json;

    public SocketHub(JsonMapper json) {
        this.json = json;
    }

    public void join(UUID doc, String clientId, WebSocketSession session) {
        docs.computeIfAbsent(doc, d -> new ConcurrentHashMap<>()).put(clientId, session);
    }

    public void leave(UUID doc, String clientId, WebSocketSession session) {
        docs.computeIfPresent(doc, (d, tabs) -> {
            // Si la pestaña ya reconectó con otro socket, el viejo no la saca.
            tabs.computeIfPresent(clientId, (c, s) -> s.getId().equals(session.getId()) ? null : s);
            return tabs.isEmpty() ? null : tabs;
        });
    }

    public void deliver(UUID doc, JsonNode message) {
        docs.getOrDefault(doc, Map.of()).forEach((clientId, session) -> send(session, clientId, message));
    }

    /** La misma revisión es un ack para quien la escribió y un cambio ajeno para los demás. */
    public void send(WebSocketSession session, String clientId, JsonNode message) {
        String type = message.path("type").asString("");
        String author = message.path("client").asString("");
        if (message.has("to") && !message.path("to").asString("").equals(clientId)) {
            return;
        }
        Object out = message;
        if (author.equals(clientId)) {
            if (type.equals("cursor")) {
                return;
            }
            if (type.equals("op")) {
                Map<String, Object> ack = new LinkedHashMap<>();
                ack.put("type", "ack");
                ack.put("rev", message.path("rev").asLong(0));
                ack.put("seq", message.path("seq").asLong(0));
                out = ack;
            }
        }
        write(session, out);
    }

    public void write(WebSocketSession session, Object message) {
        try {
            session.sendMessage(new TextMessage(json.writeValueAsString(message)));
        } catch (IOException | IllegalStateException e) {
            log.debug("no se pudo escribir en {}: {}", session.getId(), e.toString());
        }
    }
}
