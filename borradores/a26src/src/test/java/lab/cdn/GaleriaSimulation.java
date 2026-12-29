package lab.cdn;

import static io.gatling.javaapi.core.CoreDsl.atOnceUsers;
import static io.gatling.javaapi.core.CoreDsl.constantUsersPerSec;
import static io.gatling.javaapi.core.CoreDsl.global;
import static io.gatling.javaapi.core.CoreDsl.listFeeder;
import static io.gatling.javaapi.core.CoreDsl.scenario;
import static io.gatling.javaapi.http.HttpDsl.http;
import static io.gatling.javaapi.http.HttpDsl.status;

import io.gatling.javaapi.core.ScenarioBuilder;
import io.gatling.javaapi.core.Simulation;
import io.gatling.javaapi.http.HttpProtocolBuilder;
import java.util.List;
import java.util.Map;
import java.util.stream.IntStream;

/**
 * Carga sobre la galería. Por defecto va a Nginx; con -Dobjetivo=http://localhost:8081
 * va directo al origen, para comparar.
 */
public class GaleriaSimulation extends Simulation {

    private final HttpProtocolBuilder protocolo =
            http.baseUrl(System.getProperty("objetivo", "http://localhost:8080"));

    private final List<Map<String, Object>> fotos = IntStream.rangeClosed(1, 8)
            .boxed()
            .flatMap(id -> IntStream.of(320, 640, 1200)
                    .mapToObj(w -> Map.<String, Object>of("id", id, "w", w)))
            .toList();

    private final ScenarioBuilder mirar = scenario("mirar la galería")
            .feed(listFeeder(fotos).random())
            .exec(http("imagen").get("/img/#{id}?w=#{w}").check(status().is(200)));

    {
        setUp(mirar.injectOpen(atOnceUsers(20), constantUsersPerSec(100).during(30)))
                .protocols(protocolo)
                .assertions(global().failedRequests().percent().is(0.0));
    }
}
