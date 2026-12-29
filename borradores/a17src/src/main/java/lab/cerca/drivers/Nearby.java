package lab.cerca.drivers;

import java.util.List;

/** source dice de dónde salió la respuesta: "redis", o "postgres" cuando Redis no contestó. */
public record Nearby(String source, List<NearbyDriver> drivers) {
}
