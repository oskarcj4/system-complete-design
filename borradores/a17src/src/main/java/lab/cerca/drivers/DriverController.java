package lab.cerca.drivers;

import java.util.List;

import jakarta.validation.Valid;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import lab.cerca.geo.GeoPoint;
import lab.cerca.geo.ServiceArea;
import lab.cerca.history.PositionWriter;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@RestController
class DriverController {

    private final DriverService drivers;
    private final LiveDrivers live;
    private final DriverRepository repository;
    private final PositionWriter history;
    private final ServiceArea area;

    DriverController(DriverService drivers, LiveDrivers live, DriverRepository repository,
                     PositionWriter history, ServiceArea area) {
        this.drivers = drivers;
        this.live = live;
        this.repository = repository;
        this.history = history;
        this.area = area;
    }

    // En producción el id sale del token del repartidor, no de la URL.
    @PutMapping("/api/drivers/{id}/position")
    ResponseEntity<Accepted> report(@PathVariable @Min(1) int id, @Valid @RequestBody GeoPoint at) {
        area.require(at);
        Accepted result = drivers.report(id, at);
        HttpStatus status = result.live() || result.history() ? HttpStatus.ACCEPTED : HttpStatus.SERVICE_UNAVAILABLE;
        return ResponseEntity.status(status).body(result);
    }

    @DeleteMapping("/api/drivers/{id}/position")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    void offline(@PathVariable int id) {
        live.remove(id);
    }

    @GetMapping("/api/drivers/nearby")
    Nearby nearby(@Valid GeoPoint at,
                  @RequestParam(defaultValue = "1000") @Min(1) @Max(5000) int radius,
                  @RequestParam(defaultValue = "10") @Min(1) @Max(50) int limit) {
        area.require(at);
        return drivers.nearby(at, radius, limit);
    }

    @GetMapping("/api/drivers/{id}/track")
    List<TrackPoint> track(@PathVariable int id,
                           @RequestParam(defaultValue = "50") @Min(1) @Max(500) int limit) {
        return repository.track(id, limit);
    }

    @GetMapping("/api/history/stats")
    PositionWriter.Stats stats() {
        return history.stats();
    }
}
