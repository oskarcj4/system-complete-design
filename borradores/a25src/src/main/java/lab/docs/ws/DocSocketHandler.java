package lab.docs.ws;

import java.io.IOException;
import java.util.Map;
import java.util.UUID;

import lab.docs.log.Revision;
import lab.docs.log.RevisionLog;
import lab.docs.session.Bus;
import lab.docs.session.OpRequest;
import lab.docs.session.Router;
import lab.docs.snapshot.History;
import lab.docs.web.Documents;
import org.springframework.stereotype.Component;
import org.springframework.web.socket.CloseStatus;
import org.springframework.web.socket.TextMessage;
import org.springframework.web.socket.WebSocketSession;
import org.springframework.web.socket.handler.ConcurrentWebSocketSessionDecorator;
import org.springframework.web.socket.handler.TextWebSocketHandler;
import org.springframework.web.util.UriComponentsBuilder;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.json.JsonMapper;

/** /ws/docs/{id}?client=..&user=..[&since=rev]. Sin autenticación: es un laboratorio en 127.0.0.1. */
@Component
public class DocSocketHandler extends TextWebSocketHandler {

    private record Tab(UUID doc, String clientId, String user, WebSocketSession session) {
    }

    private final SocketHub hub;
    private final Router router;
    private final Bus bus;
    private final History history;
    private final RevisionLog revisions;
    private final Documents documents;
    private final JsonMapper json;

    public DocSocketHandler(SocketHub hub, Router router, Bus bus, History history, RevisionLog revisions,
                            Documents documents, JsonMapper json) {
        this.hub = hub;
        this.router = router;
        this.bus = bus;
        this.history = history;
        this.revisions = revisions;
        this.documents = documents;
        this.json = json;
    }

    @Override
    public void afterConnectionEstablished(WebSocketSession raw) throws IOException {
        raw.setTextMessageSizeLimit(1 << 20);
        var uri = UriComponentsBuilder.fromUri(raw.getUri()).build();
        String path = uri.getPath();
        String client = uri.getQueryParams().getFirst("client");
        String user = uri.getQueryParams().getFirst("user");
        String since = uri.getQueryParams().getFirst("since");
        UUID doc = UUID.fromString(path.substring(path.lastIndexOf('/') + 1));
        if (client == null || !client.matches("[A-Za-z0-9-]{1,40}")
                || user == null || !user.matches("[A-Za-z0-9_-]{1,20}") || !documents.exists(doc)) {
            raw.close(CloseStatus.BAD_DATA);
            return;
        }
        // Escriben aquí el hilo de Redis y el de la conexión: el decorador los pone en fila.
        var session = new ConcurrentWebSocketSessionDecorator(raw, 5_000, 1 << 21);
        var tab = new Tab(doc, client, user, session);
        raw.getAttributes().put("tab", tab);
        hub.join(doc, client, session);          // primero suscrito y después se lee: no queda un hueco
        if (since == null) {
            History.State state = history.load(doc);
            hub.write(session, Map.of("type", "init", "rev", state.rev(), "doc", state.text()));
        } else {
            catchUp(tab, Long.parseLong(since));
        }
    }

    /** Lo que pasó desde la revisión del cliente. Sus propios cambios vuelven como ack. */
    private void catchUp(Tab tab, long since) {
        long rev = since;
        for (Revision r : revisions.after(tab.doc(), since)) {
            hub.send(tab.session(), tab.clientId(), json.valueToTree(Bus.message(r)));
            rev = r.rev();
        }
        hub.write(tab.session(), Map.of("type", "ready", "rev", rev));
    }

    @Override
    protected void handleTextMessage(WebSocketSession raw, TextMessage message) throws IOException {
        Tab tab = (Tab) raw.getAttributes().get("tab");
        if (tab == null) {
            return;
        }
        JsonNode in = json.readTree(message.getPayload());
        switch (in.path("type").asString("")) {
            case "op" -> router.route(new OpRequest(tab.doc(), tab.clientId(), tab.user(),
                    in.path("seq").asLong(0), in.path("base").asLong(-1), in.get("op")));
            case "cursor" -> bus.toDoc(tab.doc(), Map.of("type", "cursor", "client", tab.clientId(),
                    "user", tab.user(), "pos", in.path("pos").asInt(0), "rev", in.path("rev").asLong(0)));
            case "sync" -> catchUp(tab, in.path("rev").asLong(0));
            default -> raw.close(CloseStatus.BAD_DATA);
        }
    }

    @Override
    public void afterConnectionClosed(WebSocketSession raw, CloseStatus status) {
        if (raw.getAttributes().get("tab") instanceof Tab tab) {
            hub.leave(tab.doc(), tab.clientId(), tab.session());
            bus.toDoc(tab.doc(), Map.of("type", "leave", "client", tab.clientId()));
        }
    }
}
