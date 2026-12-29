package lab.pasarela;

import static org.assertj.core.api.Assertions.assertThat;

import java.io.IOException;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.concurrent.atomic.AtomicInteger;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

import com.sun.net.httpserver.HttpServer;

import lab.pasarela.signing.WebhookSignature;
import lab.pasarela.worker.Dispatcher;

class DispatcherTest extends IntegrationTest {

    @Autowired
    Dispatcher dispatcher;

    private HttpServer shop;

    @AfterEach
    void stop() {
        if (shop != null) {
            shop.stop(0);
        }
    }

    @Test
    void reintentaHastaQueLaTiendaContestaYFirmaCadaIntento() throws IOException {
        AtomicInteger calls = new AtomicInteger();
        List<Boolean> signed = new CopyOnWriteArrayList<>();
        shop = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        shop.createContext("/aviso", exchange -> {
            String body = new String(exchange.getRequestBody().readAllBytes(), StandardCharsets.UTF_8);
            signed.add(WebhookSignature.verify("secreto-de-laboratorio-tienda-norte-0001",
                    exchange.getRequestHeaders().getFirst("Pasarela-Signature"), body,
                    Instant.now().getEpochSecond(), 300));
            exchange.sendResponseHeaders(calls.incrementAndGet() == 1 ? 500 : 200, -1);
            exchange.close();
        });
        shop.start();
        jdbc.sql("UPDATE merchants SET webhook_url = :url WHERE id = 1")
                .param("url", "http://127.0.0.1:" + shop.getAddress().getPort() + "/aviso").update();
        pay(NORTE, UUID.randomUUID(), body(1_000, "pm_card_visa"));

        dispatcher.runOnce();
        assertThat(count("webhook_deliveries WHERE delivered_at IS NOT NULL")).isZero();
        // El segundo intento queda para dentro de 10 s; aquí se adelanta el reloj de la fila.
        jdbc.sql("UPDATE webhook_deliveries SET next_attempt_at = now()").update();
        dispatcher.runOnce();

        assertThat(count("webhook_deliveries WHERE delivered_at IS NOT NULL AND attempts = 2")).isOne();
        assertThat(signed).containsExactly(true, true);
    }
}
