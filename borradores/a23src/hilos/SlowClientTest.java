package lab.chat;

import static org.junit.jupiter.api.Assertions.assertTimeoutPreemptively;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.doAnswer;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.timeout;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import java.time.Duration;
import java.util.List;
import java.util.concurrent.CountDownLatch;

import org.junit.jupiter.api.Test;

import org.springframework.web.socket.CloseStatus;
import org.springframework.web.socket.WebSocketSession;

import tools.jackson.databind.json.JsonMapper;

import lab.chat.protocol.ServerFrames;
import lab.chat.session.ClientSession;

/** Solo vale para la versión con hilos: con el lock, send() se quedaría esperando al cliente lento. */
class SlowClientTest {

    @Test
    void a_client_that_does_not_read_blocks_nobody_and_is_dropped() throws Exception {
        var release = new CountDownLatch(1);
        var socket = mock(WebSocketSession.class);
        when(socket.isOpen()).thenReturn(true);
        doAnswer(call -> {
            release.await();                                  // la escritura no termina
            return null;
        }).when(socket).sendMessage(any());
        var session = new ClientSession("lento", 1, socket, JsonMapper.builder().build(), after -> List.of());

        assertTimeoutPreemptively(Duration.ofSeconds(5), () -> {
            for (int i = 0; i < 1500; i++) {
                session.send(new ServerFrames.Welcome("x"));
            }
        });

        verify(socket, timeout(5000).atLeastOnce()).close(CloseStatus.SESSION_NOT_RELIABLE);
        release.countDown();
    }
}
