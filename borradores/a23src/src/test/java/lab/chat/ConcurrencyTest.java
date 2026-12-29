package lab.chat;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.doAnswer;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

import java.time.Instant;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.Callable;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.stream.LongStream;

import org.junit.jupiter.api.Test;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.web.socket.TextMessage;
import org.springframework.web.socket.WebSocketSession;

import tools.jackson.databind.json.JsonMapper;

import lab.chat.mail.Mailbox;
import lab.chat.protocol.ServerFrames;
import lab.chat.protocol.ServerFrames.Message;
import lab.chat.session.ClientSession;

class ConcurrencyTest extends IntegrationTest {

    @Autowired
    private Mailbox mailbox;

    /** Prepara las tareas y las suelta a la vez con un CountDownLatch. */
    private static <T> List<T> allAtOnce(List<Callable<T>> tasks) throws Exception {
        var start = new CountDownLatch(1);
        try (var pool = Executors.newVirtualThreadPerTaskExecutor()) {
            var futures = tasks.stream().map(task -> pool.submit(() -> {
                start.await();
                return task.call();
            })).toList();
            start.countDown();
            var results = new ArrayList<T>();
            for (var future : futures) {
                results.add(future.get(20, TimeUnit.SECONDS));
            }
            return results;
        }
    }

    @Test
    void concurrent_senders_get_seqs_without_gaps() throws Exception {
        List<Callable<Long>> tasks = new ArrayList<>();
        for (int i = 0; i < 50; i++) {
            String sender = "u" + i;
            tasks.add(() -> mailbox.store(sender, UUID.randomUUID(), "beto", "hola").seq());
        }
        var seqs = allAtOnce(tasks).stream().sorted().toList();

        assertEquals(LongStream.rangeClosed(1, 50).boxed().toList(), seqs);
    }

    @Test
    void the_same_message_from_two_connections_is_stored_once() throws Exception {
        UUID id = UUID.randomUUID();
        List<Callable<Boolean>> tasks = Collections.nCopies(20,
                () -> mailbox.store("ana", id, "beto", "hola").duplicate());

        var duplicates = allAtOnce(tasks).stream().filter(d -> d).count();

        assertEquals(19, duplicates);
        assertEquals(1, count("SELECT last_seq FROM mailbox_counters WHERE recipient = 'beto'"));
    }

    @Test
    void one_session_is_never_written_by_two_threads() throws Exception {
        var writing = new AtomicBoolean();
        var overlaps = new AtomicInteger();
        var written = Collections.synchronizedList(new ArrayList<String>());
        var socket = mock(WebSocketSession.class);
        when(socket.isOpen()).thenReturn(true);
        doAnswer(call -> {
            if (!writing.compareAndSet(false, true)) {
                overlaps.incrementAndGet();
            }
            written.add(((TextMessage) call.getArgument(0)).getPayload());
            Thread.sleep(1);                                  // una escritura que tarda abre la ventana
            writing.set(false);
            return null;
        }).when(socket).sendMessage(any());

        var inbox = LongStream.rangeClosed(1, 30)
                .mapToObj(seq -> new Message(seq, UUID.randomUUID(), "ana", "m" + seq, Instant.EPOCH))
                .toList();
        var session = new ClientSession("beto", 1, socket, JsonMapper.builder().build(),
                after -> inbox.stream().filter(m -> m.seq() > after).limit(10).toList());

        List<Callable<Void>> tasks = new ArrayList<>();
        for (int i = 0; i < 20; i++) {
            tasks.add(() -> {
                session.drain();
                return null;
            });
            tasks.add(() -> {
                session.send(new ServerFrames.Welcome("x"));
                return null;
            });
        }
        allAtOnce(tasks);
        eventually(() -> written.size() >= 50);               // 30 mensajes y 20 frames sueltos

        assertEquals(0, overlaps.get());
        var messages = written.stream().filter(w -> w.contains("\"message\"")).toList();
        assertEquals(30, messages.size(), "cada mensaje una sola vez");
        for (int i = 0; i < 30; i++) {
            assertTrue(messages.get(i).contains("\"seq\":" + (i + 1) + ","), "en orden");
        }
    }
}
