package lab.pedidos;

import static org.assertj.core.api.Assertions.assertThat;

import java.net.URI;
import java.util.concurrent.BlockingQueue;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.TimeUnit;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.web.server.LocalServerPort;
import org.springframework.context.annotation.Import;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.web.socket.TextMessage;
import org.springframework.web.socket.WebSocketSession;
import org.springframework.web.socket.client.standard.StandardWebSocketClient;
import org.springframework.web.socket.handler.TextWebSocketHandler;

import lab.pedidos.order.OrderService;
import lab.pedidos.tracking.Publisher;
import lab.pedidos.tracking.WsTickets;

/** Con un puerto de verdad: un WebSocket no pasa por MockMvc. */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT,
        properties = "app.background=false")
@ActiveProfiles({"api", "worker"})
@Import(TestcontainersConfig.class)
class TrackingTest {

    @LocalServerPort
    private int port;
    @Autowired
    private OrderService orders;
    @Autowired
    private WsTickets tickets;
    @Autowired
    private Publisher publisher;

    private final BlockingQueue<String> received = new LinkedBlockingQueue<>();

    private WebSocketSession connect(String ticket) throws Exception {
        var handler = new TextWebSocketHandler() {
            @Override
            protected void handleTextMessage(WebSocketSession session, TextMessage message) {
                received.add(message.getPayload());
            }
        };
        return new StandardWebSocketClient()
                .execute(handler, null, URI.create("ws://localhost:" + port + "/ws?ticket=" + ticket))
                .get(5, TimeUnit.SECONDS);
    }

    @Test
    void sendsASnapshotAndThenWhatIsPublished() throws Exception {
        long id = orders.create("ana", java.util.List.of(new OrderService.Item(1, 1))).id();
        String ticket = tickets.issue(id);

        try (WebSocketSession session = connect(ticket)) {
            assertThat(received.poll(5, TimeUnit.SECONDS)).contains("snapshot", "CREATED");

            publisher.position(id, 14.6, -90.5);

            assertThat(received.poll(5, TimeUnit.SECONDS)).contains("position", "14.6");
        }

        // El ticket sirve una sola vez.
        assertThat(tickets.redeem(ticket)).isEmpty();
    }
}
