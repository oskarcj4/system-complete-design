package lab.recetas.carga;

import static io.gatling.javaapi.core.CoreDsl.constantUsersPerSec;
import static io.gatling.javaapi.core.CoreDsl.global;
import static io.gatling.javaapi.core.CoreDsl.listFeeder;
import static io.gatling.javaapi.core.CoreDsl.scenario;
import static io.gatling.javaapi.http.HttpDsl.http;
import static io.gatling.javaapi.http.HttpDsl.status;

import io.gatling.javaapi.core.Simulation;
import java.time.Duration;
import java.util.List;
import java.util.Map;
import java.util.stream.Stream;

/** La misma mezcla de búsquedas contra un motor: -Dmotor=pg o -Dmotor=es. No es una prueba de JUnit. */
public class BusquedaSimulation extends Simulation {

    private static final String MOTOR = System.getProperty("motor", "es");
    private static final int POR_SEGUNDO = Integer.getInteger("rps", 50);

    public BusquedaSimulation() {
        List<Map<String, Object>> consultas = Stream
                .of("lentejas", "torta de chocolate", "zanahorria", "pollo al horno", "sopa", "arroz con verduras")
                .map(q -> Map.<String, Object>of("q", q))
                .toList();
        var buscar = scenario("buscar")
                .feed(listFeeder(consultas).random())
                .exec(http("buscar")
                        .get("/buscar")
                        .queryParam("q", "#{q}")
                        .queryParam("motor", MOTOR)
                        .check(status().is(200)));
        setUp(buscar.injectOpen(constantUsersPerSec(POR_SEGUNDO).during(Duration.ofSeconds(60))))
                .protocols(http.baseUrl("http://localhost:8080"))
                .assertions(global().successfulRequests().percent().gt(99.0));
    }
}
