package lab.chat;

import static org.assertj.core.api.Assertions.assertThat;

import com.zaxxer.hikari.HikariDataSource;
import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.UUID;
import java.util.function.BooleanSupplier;
import javax.sql.DataSource;
import lab.chat.store.ConversationStore;
import lab.chat.store.MessageRow;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.Timeout;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.boot.test.web.server.LocalServerPort;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Import;
import org.springframework.context.annotation.Primary;
import reactor.core.publisher.Flux;

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT, properties = "chat.heartbeat=200ms")
@Import({TestcontainersConfig.class, StreamingTest.Fake.class})
@Timeout(60)
class StreamingTest {

    @TestConfiguration(proxyBeanMethods = false)
    static class Fake {
        @Bean
        @Primary
        ScriptedModel scriptedModel() {
            return new ScriptedModel();
        }
    }

    @LocalServerPort
    int port;
    @Autowired
    ScriptedModel model;
    @Autowired
    ConversationStore store;
    @Autowired
    DataSource dataSource;

    private final HttpClient http = HttpClient.newHttpClient();

    @BeforeEach
    void reset() {
        model.script = Flux.just("Hola", ", ", "mundo");
        model.cancelled.set(0);
    }

    @Test
    void transmiteGuardaYRepiteSinVolverAGenerar() throws Exception {
        UUID conversation = store.create();
        UUID key = UUID.randomUUID();

        String first = new String(send(conversation, key, "saluda").body().readAllBytes(), StandardCharsets.UTF_8);
        assertThat(first).contains("event:start", "event:token", "event:done");
        MessageRow answer = store.messages(conversation).getLast();
        assertThat(answer.status()).isEqualTo("complete");
        assertThat(answer.content()).isEqualTo("Hola, mundo");

        int prompts = model.prompts.size();
        String again = new String(send(conversation, key, "saluda").body().readAllBytes(), StandardCharsets.UTF_8);
        assertThat(again).contains("Hola, mundo", "\"replayed\":true");
        assertThat(model.prompts).hasSize(prompts);
        assertThat(store.messages(conversation)).hasSize(2);
    }

    @Test
    void mientrasGeneraNoRetieneConexiones() throws Exception {
        model.script = Flux.concat(Flux.just("Uno"), Flux.never());
        UUID conversation = store.create();

        try (InputStream body = send(conversation, UUID.randomUUID(), "espera").body()) {
            readUntil(body, "event:token");
            var pool = ((HikariDataSource) dataSource).getHikariPoolMXBean();
            await(() -> pool.getActiveConnections() == 0);

            assertThat(send(conversation, UUID.randomUUID(), "otra").statusCode()).isEqualTo(409);
        }
        await(() -> store.messages(conversation).getLast().status().equals("cancelled"));
    }

    @Test
    void siElClienteSeVaSeCancelaYSeGuardaLoQueHabia() throws Exception {
        model.script = Flux.concat(Flux.just("Uno ", "dos"), Flux.never());
        UUID conversation = store.create();

        try (InputStream body = send(conversation, UUID.randomUUID(), "cuenta").body()) {
            readUntil(body, "dos");
        }

        await(() -> model.cancelled.get() == 1);
        await(() -> store.messages(conversation).getLast().status().equals("cancelled"));
        assertThat(store.messages(conversation).getLast().content()).isEqualTo("Uno dos");
    }

    @Test
    void siElModeloFallaQuedaEnError() throws Exception {
        model.script = Flux.error(new IllegalStateException("sin Ollama"));
        UUID conversation = store.create();

        String body = new String(send(conversation, UUID.randomUUID(), "hola").body().readAllBytes(),
                StandardCharsets.UTF_8);

        assertThat(body).contains("event:error", "model_unavailable");
        assertThat(store.messages(conversation).getLast().status()).isEqualTo("error");
    }

    private HttpResponse<InputStream> send(UUID conversation, UUID key, String text)
            throws IOException, InterruptedException {
        var request = HttpRequest.newBuilder(
                        URI.create("http://127.0.0.1:" + port + "/api/conversations/" + conversation + "/messages"))
                .header("Content-Type", "application/json")
                .header("Idempotency-Key", key.toString())
                .POST(HttpRequest.BodyPublishers.ofString("{\"content\":\"" + text + "\"}"))
                .build();
        return http.send(request, HttpResponse.BodyHandlers.ofInputStream());
    }

    private static void readUntil(InputStream body, String needle) throws IOException {
        var reader = new BufferedReader(new InputStreamReader(body, StandardCharsets.UTF_8));
        String line;
        while ((line = reader.readLine()) != null) {
            if (line.contains(needle)) {
                return;
            }
        }
        throw new AssertionError("el stream terminó sin " + needle);
    }

    private static void await(BooleanSupplier condition) throws InterruptedException {
        long deadline = System.nanoTime() + Duration.ofSeconds(10).toNanos();
        while (!condition.getAsBoolean()) {
            assertThat(System.nanoTime()).as("se acabó el tiempo").isLessThan(deadline);
            Thread.sleep(50);
        }
    }
}
