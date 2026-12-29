package lab.chat.routing;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.dao.DataAccessException;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.stereotype.Component;
import org.springframework.web.socket.CloseStatus;

import tools.jackson.databind.JsonNode;
import tools.jackson.databind.json.JsonMapper;

import lab.chat.AppProps;
import lab.chat.registry.SessionRegistry;
import lab.chat.session.LocalSessions;

/** Lleva un aviso hasta el pod donde está la persona. Todo aquí es una pista: la garantía es el buzón. */
@Component
public class Router {

    private static final Logger log = LoggerFactory.getLogger(Router.class);

    private final SessionRegistry registry;
    private final LocalSessions sessions;
    private final StringRedisTemplate redis;
    private final JsonMapper json;
    private final AppProps props;

    public Router(SessionRegistry registry, LocalSessions sessions, StringRedisTemplate redis, JsonMapper json,
            AppProps props) {
        this.registry = registry;
        this.sessions = sessions;
        this.redis = redis;
        this.json = json;
        this.props = props;
    }

    public static String channel(String pod) {
        return "pod:" + pod;
    }

    /** Hay correo para user. */
    public void wake(String user) {
        route(new Envelope("wake", user, 0, null));
    }

    /** Un recibo: si se pierde, el cliente lo pregunta con status al reconectar. */
    public void frame(String user, Object frame) {
        route(new Envelope("frame", user, 0, json.valueToTree(frame)));
    }

    public void evict(String pod, String user, long newEpoch) {
        publish(pod, new Envelope("evict", user, newEpoch, null));
    }

    private void route(Envelope envelope) {
        if (sessions.get(envelope.user()).isPresent()) {
            apply(envelope);
            return;
        }
        try {
            registry.lookup(envelope.user()).ifPresent(entry -> {
                // PUBLISH devuelve cuántos suscriptores lo recibieron. Cero: ese pod ya no existe.
                if (!entry.pod().equals(props.pod()) && publish(entry.pod(), envelope) > 0) {
                    return;
                }
                if (registry.remove(envelope.user(), entry)) {
                    log.info("entrada vieja de {} borrada: {} no escucha", envelope.user(), entry.pod());
                }
            });
        } catch (DataAccessException e) {
            log.warn("sin registro, {} queda para el buzón: {}", envelope.user(), e.getMessage());
        }
    }

    private long publish(String pod, Envelope envelope) {
        Long receivers = redis.convertAndSend(channel(pod), json.writeValueAsString(envelope));
        return receivers == null ? 0 : receivers;
    }

    /** Lo que hace el pod que tiene la conexión, venga el aviso de Redis o de sí mismo. */
    public void apply(Envelope envelope) {
        sessions.get(envelope.user()).ifPresent(session -> {
            switch (envelope.kind()) {
                case "wake" -> session.drain();
                case "frame" -> {
                    JsonNode frame = envelope.frame();
                    session.send(frame);
                }
                case "evict" -> {
                    if (session.epoch() < envelope.epoch()) {
                        session.close(CloseStatus.NORMAL);
                    }
                }
                default -> log.warn("aviso desconocido: {}", envelope.kind());
            }
        });
    }
}
