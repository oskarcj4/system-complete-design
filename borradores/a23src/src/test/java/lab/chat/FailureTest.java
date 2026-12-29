package lab.chat;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;

import org.junit.jupiter.api.Test;

import org.springframework.beans.factory.annotation.Autowired;

import lab.chat.registry.SessionRegistry;
import lab.chat.session.Background;

class FailureTest extends IntegrationTest {

    @Autowired
    private Background background;
    @Autowired
    private SessionRegistry registry;

    @Test
    void without_ack_the_message_is_sent_again() throws Exception {
        try (var ana = new TestClient(port, "ana"); var beto = new TestClient(port, "beto")) {
            ana.send("beto", "hola");
            var first = beto.await("message");

            background.redeliver();

            var again = beto.await("message");
            assertEquals(first.get("id").asString(), again.get("id").asString());
            assertEquals(first.get("seq").asLong(), again.get("seq").asLong());
        }
    }

    @Test
    void a_stale_entry_is_deleted_and_the_message_waits() throws Exception {
        redis.opsForValue().set("sess:carla", "0|chat-fantasma");
        try (var ana = new TestClient(port, "ana")) {
            ana.send("carla", "estás?");
            ana.await("sent");

            eventually(() -> redis.opsForValue().get("sess:carla") == null);
        }
        assertEquals(1, count("SELECT count(*) FROM messages WHERE delivered_at IS NULL"));
    }

    @Test
    void an_old_connection_cannot_delete_a_newer_entry() {
        long old = registry.nextEpoch("ana");
        long current = registry.nextEpoch("ana");
        registry.register("ana", current);

        registry.remove("ana", new SessionRegistry.Entry(old, "prueba"));
        assertEquals(current, registry.lookup("ana").orElseThrow().epoch());

        registry.register("ana", old);                       // un registro que llega tarde
        assertEquals(current, registry.lookup("ana").orElseThrow().epoch());
    }

    @Test
    void closing_the_connection_removes_the_entry() throws Exception {
        try (var ana = new TestClient(port, "ana")) {
            assertEquals("prueba", registry.lookup("ana").orElseThrow().pod());
        }
        eventually(() -> redis.opsForValue().get("sess:ana") == null);
        assertNull(redis.opsForValue().get("sess:ana"));
    }
}
