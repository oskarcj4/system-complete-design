package lab.cobros;

import static org.assertj.core.api.Assertions.assertThat;
import static org.awaitility.Awaitility.await;

import java.io.IOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.util.List;
import java.util.concurrent.Callable;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.context.annotation.Import;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.test.context.ActiveProfiles;

import lab.cobros.worker.Processor;

/** Kafka y PostgreSQL de verdad. Cada prueba usa su período y su cliente para no pisarse con las otras. */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT, properties = {
        "spring.flyway.enabled=true", "spring.kafka.listener.poll-timeout=200ms",
        "cobros.order-guard=true", "cobros.retry-first=1s", "cobros.retry-second=2s"})
@ActiveProfiles({"api", "worker", "reports"})
@Import(TestcontainersConfig.class)
class CobrosTest {

    @Value("${local.server.port}")
    int port;

    @Autowired
    JdbcClient jdbc;

    @Autowired
    Processor processor;

    private final HttpClient http = HttpClient.newHttpClient();

    @Test
    void pedirDosVecesElMismoCobroCobraUnaVez() throws Exception {
        send("POST", "/api/cobros", "{\"periodo\":\"2027-01\"}");
        send("POST", "/api/cobros", "{\"periodo\":\"2027-01\"}");
        await().atMost(Duration.ofSeconds(40)).until(() -> charges("2027-01") == 30);
        await().during(Duration.ofSeconds(3)).atMost(Duration.ofSeconds(6)).until(() -> charges("2027-01") == 30);
    }

    @Test
    void unMensajeQueNoSeLeeVaALaDlqYNoFrenaALosDemas() throws Exception {
        send("POST", "/api/veneno", "{\"cliente\":\"cus-30\"}");
        await().atMost(Duration.ofSeconds(30))
                .untilAsserted(() -> assertThat(send("GET", "/api/dlq", null)).contains("esto no es json"));
    }

    @Test
    void loQueFallaSiempreTerminaEnLaDlqYSePuedeReinyectar() throws Exception {
        send("POST", "/api/clientes/cus-02/fallas", "{\"tipo\":\"cobro.pedido\",\"veces\":-1}");
        send("POST", "/api/cobros", "{\"periodo\":\"2027-02\"}");
        await().atMost(Duration.ofSeconds(40))
                .untilAsserted(() -> assertThat(send("GET", "/api/dlq", null)).contains("cobro:cus-02:2027-02"));
        assertThat(charged("cus-02", "2027-02")).isEmpty();

        send("POST", "/api/clientes/cus-02/fallas", "{\"tipo\":\"cobro.pedido\",\"veces\":0}");
        send("POST", "/api/dlq/reinyectar", "");
        await().atMost(Duration.ofSeconds(40)).until(() -> charged("cus-02", "2027-02").size() == 1);
    }

    /** El cambio de precio falla una vez; el cobro que venía detrás tiene que esperarlo. */
    @Test
    void elCobroNoSeAdelantaAlCambioDePrecio() throws Exception {
        send("POST", "/api/clientes/cus-03/fallas", "{\"tipo\":\"precio.cambiado\",\"veces\":1}");
        send("PUT", "/api/clientes/cus-03/precio", "{\"precio\":1990}");
        send("POST", "/api/cobros", "{\"periodo\":\"2027-03\"}");
        await().atMost(Duration.ofSeconds(40))
                .untilAsserted(() -> assertThat(charged("cus-03", "2027-03")).containsExactly(1990));
    }

    /** Dos procesos con el mismo evento en la mano, como después de un rebalanceo. */
    @Test
    void elMismoEventoEnDosHilosALaVezSeAplicaUnaVez() throws Exception {
        Event event = new Event("cobro:cus-04:2030-01", Event.CHARGE_DUE, "cus-04", 1, "2030-01", null);
        CountDownLatch start = new CountDownLatch(1);
        try (ExecutorService pool = Executors.newFixedThreadPool(2)) {
            Callable<Processor.Result> work = () -> {
                start.await();
                return processor.process("cobranza", event);
            };
            Future<Processor.Result> first = pool.submit(work);
            Future<Processor.Result> second = pool.submit(work);
            start.countDown();
            assertThat(List.of(first.get(10, TimeUnit.SECONDS), second.get(10, TimeUnit.SECONDS)))
                    .containsExactlyInAnyOrder(Processor.Result.APPLIED, Processor.Result.DUPLICATE);
        }
        assertThat(charged("cus-04", "2030-01")).hasSize(1);
    }

    private long charges(String period) {
        return jdbc.sql("SELECT count(*) FROM charges WHERE period = :p").param("p", period)
                .query(Long.class).single();
    }

    private List<Integer> charged(String customer, String period) {
        return jdbc.sql("SELECT amount_cents FROM charges WHERE customer_id = :c AND period = :p")
                .param("c", customer).param("p", period).query(Integer.class).list();
    }

    private String send(String method, String path, String body) throws IOException, InterruptedException {
        HttpRequest request = HttpRequest.newBuilder(URI.create("http://localhost:" + port + path))
                .header("Content-Type", "application/json")
                .method(method, body == null ? HttpRequest.BodyPublishers.noBody()
                        : HttpRequest.BodyPublishers.ofString(body))
                .build();
        HttpResponse<String> response = http.send(request, HttpResponse.BodyHandlers.ofString());
        assertThat(response.statusCode()).isLessThan(300);
        return response.body();
    }
}
