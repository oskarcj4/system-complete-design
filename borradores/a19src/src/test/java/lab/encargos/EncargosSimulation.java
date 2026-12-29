package lab.encargos;

import static io.gatling.javaapi.core.CoreDsl.StringBody;
import static io.gatling.javaapi.core.CoreDsl.constantUsersPerSec;
import static io.gatling.javaapi.core.CoreDsl.exec;
import static io.gatling.javaapi.core.CoreDsl.scenario;
import static io.gatling.javaapi.http.HttpDsl.http;
import static io.gatling.javaapi.http.HttpDsl.status;

import java.time.Duration;

import io.gatling.javaapi.core.ScenarioBuilder;
import io.gatling.javaapi.core.Simulation;
import io.gatling.javaapi.http.HttpProtocolBuilder;

public class EncargosSimulation extends Simulation {

    private final int rps = Integer.getInteger("rps", 10);
    private final int segundos = Integer.getInteger("seconds", 120);
    private final int duracionMs = Integer.getInteger("duracionMs", 500);

    // Sin conexiones compartidas: cada usuario abre la suya y el Service elige pod cada vez.
    private final HttpProtocolBuilder protocolo = http
            .baseUrl(System.getProperty("url", "http://localhost:8080"))
            .contentTypeHeader("application/json");

    private final ScenarioBuilder encargar = scenario("encargar").exec(
            exec(http("POST encargo")
                    .post("/api/encargos")
                    .body(StringBody("{\"duracionMs\": " + duracionMs + "}"))
                    .check(status().in(201, 202))));

    {
        setUp(encargar.injectOpen(constantUsersPerSec(rps).during(Duration.ofSeconds(segundos))))
                .protocols(protocolo);
    }
}
