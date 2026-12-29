package banco;

import static io.gatling.javaapi.core.CoreDsl.*;
import static io.gatling.javaapi.http.HttpDsl.*;

import io.gatling.javaapi.core.ScenarioBuilder;
import io.gatling.javaapi.core.Simulation;
import io.gatling.javaapi.http.HttpProtocolBuilder;
import java.time.Duration;
import java.util.Iterator;
import java.util.Map;
import java.util.UUID;
import java.util.stream.Stream;

/** N usuarios a la vez; cada uno pide varias generaciones, una detrás de otra. */
public class GenerarSimulation extends Simulation {

    private final int usuarios = Integer.getInteger("usuarios", 4);
    private final int rondas = Integer.getInteger("rondas", 3);
    private final String modelo = System.getProperty("modelo", "qwen2.5:0.5b-instruct-q4_K_M");

    private final HttpProtocolBuilder protocolo = http
            .baseUrl(System.getProperty("base", "http://localhost:8080"))
            .contentTypeHeader("application/json");

    private final Iterator<Map<String, Object>> temas = Stream
            .generate(() -> Map.<String, Object>of("tema", UUID.randomUUID().toString()))
            .iterator();

    private final ScenarioBuilder escenario = scenario("generar")
            .repeat(rondas).on(
                    feed(temas).exec(http("POST /api/generar")
                            .post("/api/generar")
                            .requestTimeout(Duration.ofSeconds(130))
                            .body(StringBody("""
                                    {"modelo":"%s","maxTokens":64,
                                     "prompt":"Ticket #{tema}. Explica qué es una cola de mensajes."}
                                    """.formatted(modelo)))
                            .check(status().is(200))));

    {
        setUp(escenario.injectOpen(atOnceUsers(usuarios)))
                .protocols(protocolo)
                .maxDuration(Duration.ofMinutes(20))
                .assertions(global().failedRequests().count().is(0L));
    }
}
