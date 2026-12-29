package lab.chat.ws;

import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.stream.Collectors;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.dao.DataAccessException;
import org.springframework.stereotype.Component;
import org.springframework.web.socket.CloseStatus;
import org.springframework.web.socket.TextMessage;
import org.springframework.web.socket.WebSocketSession;
import org.springframework.web.socket.handler.TextWebSocketHandler;

import tools.jackson.core.JacksonException;
import tools.jackson.databind.json.JsonMapper;

import lab.chat.AppProps;
import lab.chat.mail.Mailbox;
import lab.chat.mail.Mailbox.Changed;
import lab.chat.protocol.ClientFrame;
import lab.chat.protocol.ServerFrames;
import lab.chat.registry.SessionRegistry;
import lab.chat.routing.Router;
import lab.chat.session.ClientSession;
import lab.chat.session.LocalSessions;

/** El protocolo: una conexión por persona y cinco tipos de frame. */
@Component
public class ChatHandler extends TextWebSocketHandler {

    private static final Logger log = LoggerFactory.getLogger(ChatHandler.class);

    private final ConcurrentHashMap<String, ClientSession> bySocket = new ConcurrentHashMap<>();
    private final LocalSessions sessions;
    private final SessionRegistry registry;
    private final Mailbox mailbox;
    private final Router router;
    private final JsonMapper json;
    private final AppProps props;

    public ChatHandler(LocalSessions sessions, SessionRegistry registry, Mailbox mailbox, Router router,
            JsonMapper json, AppProps props) {
        this.sessions = sessions;
        this.registry = registry;
        this.mailbox = mailbox;
        this.router = router;
        this.json = json;
        this.props = props;
    }

    @Override
    public void afterConnectionEstablished(WebSocketSession socket) {
        String user = (String) socket.getAttributes().get("user");
        long epoch = 0;
        try {
            epoch = registry.nextEpoch(user);
        } catch (DataAccessException e) {
            log.warn("{} entra sin registro: {}", user, e.getMessage());
        }
        var session = new ClientSession(user, epoch, socket, json,
                after -> mailbox.pendingAfter(user, after, props.batchSize()));
        bySocket.put(socket.getId(), session);
        sessions.put(session).ifPresent(old -> old.close(CloseStatus.NORMAL));
        announce(user, epoch);
        session.send(new ServerFrames.Welcome(props.pod()));
        session.drain();
    }

    /** Escribe la entrada del registro y avisa al pod anterior que suelte su conexión. */
    private void announce(String user, long epoch) {
        try {
            registry.register(user, epoch)
                    .filter(old -> !old.pod().equals(props.pod()))
                    .ifPresent(old -> router.evict(old.pod(), user, epoch));
            registry.seen(user);
        } catch (DataAccessException e) {
            log.warn("no se pudo registrar a {}: {}", user, e.getMessage());
        }
    }

    @Override
    protected void handleTextMessage(WebSocketSession socket, TextMessage message) {
        ClientSession session = bySocket.get(socket.getId());
        ClientFrame frame;
        try {
            frame = json.readValue(message.getPayload(), ClientFrame.class);
        } catch (JacksonException e) {
            session.send(new ServerFrames.Error("bad_json", null));
            return;
        }
        switch (String.valueOf(frame.type())) {
            case "send" -> send(session, frame);
            case "delivered" -> {
                if (frame.seq() != null) {
                    receipts("delivered", mailbox.markDelivered(session.user(), frame.seq()));
                }
            }
            case "read" -> {
                if (frame.seq() != null && frame.from() != null) {
                    receipts("read", mailbox.markRead(session.user(), frame.from(), frame.seq()));
                }
            }
            case "status" -> status(session, frame.ids() == null ? List.of() : frame.ids());
            case "presence" -> presence(session, String.valueOf(frame.user()));
            default -> session.send(new ServerFrames.Error("unknown_type", frame.id()));
        }
    }

    private void send(ClientSession session, ClientFrame frame) {
        if (frame.id() == null || frame.to() == null || !Admission.USER.matcher(frame.to()).matches()
                || frame.text() == null || frame.text().isEmpty() || frame.text().length() > 4000) {
            session.send(new ServerFrames.Error("bad_send", frame.id()));
            return;
        }
        Mailbox.Stored stored;
        try {
            stored = mailbox.store(session.user(), frame.id(), frame.to(), frame.text());
        } catch (DataAccessException e) {
            // Sin guardar no hay primer tilde: el cliente reintenta con el mismo id.
            log.error("no se pudo guardar de {}", session.user(), e);
            session.send(new ServerFrames.Error("not_saved", frame.id()));
            return;
        }
        // Desde esta línea el mensaje sobrevive a cualquier falla del resto del camino.
        session.send(new ServerFrames.Sent(frame.id(), stored.seq()));
        router.wake(frame.to());
    }

    private void receipts(String state, List<Changed> changed) {
        Map<String, List<UUID>> bySender = changed.stream().collect(
                Collectors.groupingBy(Changed::sender, Collectors.mapping(Changed::id, Collectors.toList())));
        bySender.forEach((sender, ids) -> router.frame(sender, new ServerFrames.Receipt(state, ids)));
    }

    private void status(ClientSession session, List<UUID> ids) {
        var found = mailbox.statusOf(session.user(), ids);
        var read = found.stream().filter(Mailbox.Status::read).map(Mailbox.Status::id).toList();
        var delivered = found.stream().filter(s -> s.delivered() && !s.read()).map(Mailbox.Status::id).toList();
        if (!delivered.isEmpty()) {
            session.send(new ServerFrames.Receipt("delivered", delivered));
        }
        if (!read.isEmpty()) {
            session.send(new ServerFrames.Receipt("read", read));
        }
    }

    private void presence(ClientSession session, String user) {
        try {
            session.send(new ServerFrames.Presence(user, registry.lookup(user).isPresent(),
                    registry.lastSeen(user).orElse(null)));
        } catch (DataAccessException e) {
            session.send(new ServerFrames.Error("presence_unknown", null));
        }
    }

    @Override
    public void afterConnectionClosed(WebSocketSession socket, CloseStatus status) {
        ClientSession session = bySocket.remove(socket.getId());
        if (session == null) {
            return;
        }
        sessions.remove(session);
        try {
            registry.remove(session.user(), new SessionRegistry.Entry(session.epoch(), props.pod()));
            registry.seen(session.user());
        } catch (DataAccessException e) {
            log.warn("la entrada de {} vencerá sola: {}", session.user(), e.getMessage());
        }
    }
}
