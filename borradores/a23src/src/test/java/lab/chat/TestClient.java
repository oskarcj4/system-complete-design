package lab.chat;

import static org.junit.jupiter.api.Assertions.assertNotNull;

import java.io.IOException;
import java.util.UUID;
import java.util.concurrent.BlockingQueue;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.TimeUnit;

import org.springframework.web.socket.TextMessage;
import org.springframework.web.socket.WebSocketSession;
import org.springframework.web.socket.client.standard.StandardWebSocketClient;
import org.springframework.web.socket.handler.TextWebSocketHandler;

import tools.jackson.databind.JsonNode;
import tools.jackson.databind.json.JsonMapper;

/** Un teléfono para las pruebas: guarda cada frame que llega y deja pedirlos por tipo. */
class TestClient implements AutoCloseable {

    private static final JsonMapper JSON = JsonMapper.builder().build();

    private final BlockingQueue<JsonNode> frames = new LinkedBlockingQueue<>();
    private final WebSocketSession socket;

    TestClient(int port, String user) throws Exception {
        socket = new StandardWebSocketClient().execute(new TextWebSocketHandler() {
            @Override
            protected void handleTextMessage(WebSocketSession s, TextMessage message) {
                frames.add(JSON.readTree(message.getPayload()));
            }
        }, "ws://localhost:" + port + "/ws?user=" + user).get(5, TimeUnit.SECONDS);
        await("welcome");
    }

    void write(String frame) throws IOException {
        socket.sendMessage(new TextMessage(frame));
    }

    UUID send(String to, String text) throws IOException {
        UUID id = UUID.randomUUID();
        send(id, to, text);
        return id;
    }

    void send(UUID id, String to, String text) throws IOException {
        write("{\"type\":\"send\",\"id\":\"" + id + "\",\"to\":\"" + to + "\",\"text\":\"" + text + "\"}");
    }

    /** El siguiente frame de ese tipo, dentro de 5 s. Los de otros tipos se descartan. */
    JsonNode await(String type) throws InterruptedException {
        long deadline = System.nanoTime() + TimeUnit.SECONDS.toNanos(5);
        JsonNode frame;
        while ((frame = frames.poll(deadline - System.nanoTime(), TimeUnit.NANOSECONDS)) != null) {
            if (frame.get("type").asString().equals(type)) {
                return frame;
            }
        }
        assertNotNull(frame, "no llegó ningún " + type);
        return null;
    }

    @Override
    public void close() throws IOException {
        socket.close();
    }
}
