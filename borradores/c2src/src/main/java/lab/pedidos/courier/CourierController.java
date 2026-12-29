package lab.pedidos.courier;

import java.security.Principal;
import java.util.Map;

import org.springframework.context.annotation.Profile;
import org.springframework.http.ResponseEntity;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

import lab.pedidos.tracking.Publisher;
import lab.pedidos.web.ApiError;

@RestController
@Profile("api")
public class CourierController {

    private final JdbcClient jdbc;
    private final Positions positions;
    private final Publisher publisher;

    public CourierController(JdbcClient jdbc, Positions positions, Publisher publisher) {
        this.jdbc = jdbc;
        this.positions = positions;
        this.publisher = publisher;
    }

    record Availability(boolean available) {
    }

    @PostMapping("/couriers/me/available")
    ResponseEntity<Void> available(Principal user, @RequestBody Availability body) {
        jdbc.sql("UPDATE couriers SET available = :a WHERE id = :id")
                .param("a", body.available()).param("id", user.getName()).update();
        return ResponseEntity.noContent().build();
    }

    record Location(double lat, double lon) {
    }

    @PostMapping("/couriers/me/location")
    ResponseEntity<Void> location(Principal user, @RequestBody Location at) {
        // Redis GEO no admite latitudes más allá de 85.05.
        if (Math.abs(at.lat()) > 85 || Math.abs(at.lon()) > 180) {
            throw ApiError.badRequest("Coordenadas fuera de rango");
        }
        positions.update(user.getName(), at.lat(), at.lon());
        currentOrder(user.getName()).ifPresent(order -> publisher.position(order, at.lat(), at.lon()));
        return ResponseEntity.noContent().build();
    }

    @GetMapping("/couriers/me/order")
    Map<String, Object> order(Principal user) {
        return currentOrder(user.getName())
                .<Map<String, Object>>map(id -> Map.of("orderId", id))
                .orElse(Map.of());
    }

    private java.util.Optional<Long> currentOrder(String courier) {
        return jdbc.sql("SELECT order_id FROM couriers WHERE id = :id AND order_id IS NOT NULL")
                .param("id", courier).query(Long.class).optional();
    }
}
