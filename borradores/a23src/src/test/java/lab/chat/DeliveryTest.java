package lab.chat;

import static org.junit.jupiter.api.Assertions.assertEquals;

import java.util.UUID;

import org.junit.jupiter.api.Test;

class DeliveryTest extends IntegrationTest {

    @Test
    void the_three_states_arrive_in_order() throws Exception {
        try (var ana = new TestClient(port, "ana"); var beto = new TestClient(port, "beto")) {
            var id = ana.send("beto", "hola");

            assertEquals(1, ana.await("sent").get("seq").asLong());
            var message = beto.await("message");
            assertEquals("hola", message.get("text").asString());
            assertEquals("ana", message.get("from").asString());

            beto.write("{\"type\":\"delivered\",\"seq\":1}");
            var delivered = ana.await("receipt");
            assertEquals("delivered", delivered.get("state").asString());
            assertEquals(id.toString(), delivered.get("ids").get(0).asString());

            beto.write("{\"type\":\"read\",\"from\":\"ana\",\"seq\":1}");
            assertEquals("read", ana.await("receipt").get("state").asString());
        }
    }

    @Test
    void offline_messages_arrive_in_order_on_connect() throws Exception {
        try (var ana = new TestClient(port, "ana")) {
            ana.send("beto", "uno");
            ana.await("sent");
            ana.send("beto", "dos");
            ana.await("sent");
        }
        try (var beto = new TestClient(port, "beto")) {
            assertEquals("uno", beto.await("message").get("text").asString());
            assertEquals("dos", beto.await("message").get("text").asString());
        }
    }

    @Test
    void retrying_the_same_id_stores_one_message() throws Exception {
        try (var ana = new TestClient(port, "ana")) {
            var id = ana.send("beto", "hola");
            long first = ana.await("sent").get("seq").asLong();
            ana.send(id, "beto", "hola");

            assertEquals(first, ana.await("sent").get("seq").asLong());
            assertEquals(1, count("SELECT count(*) FROM messages"));
            assertEquals(1, count("SELECT last_seq FROM mailbox_counters WHERE recipient = 'beto'"));
        }
    }

    @Test
    void a_receipt_lost_while_offline_is_recovered_with_status() throws Exception {
        UUID id;
        try (var ana = new TestClient(port, "ana")) {
            id = ana.send("beto", "hola");
            ana.await("sent");
        }
        try (var beto = new TestClient(port, "beto")) {
            beto.await("message");
            beto.write("{\"type\":\"delivered\",\"seq\":1}");
            eventually(() -> count("SELECT count(*) FROM messages WHERE delivered_at IS NOT NULL") == 1);
        }
        try (var ana = new TestClient(port, "ana")) {
            ana.write("{\"type\":\"status\",\"ids\":[\"" + id + "\"]}");
            assertEquals("delivered", ana.await("receipt").get("state").asString());
        }
    }
}
