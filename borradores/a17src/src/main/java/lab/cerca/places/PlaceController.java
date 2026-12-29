package lab.cerca.places;

import java.util.List;

import jakarta.validation.Valid;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import lab.cerca.geo.GeoPoint;
import lab.cerca.geo.ServiceArea;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
class PlaceController {

    private final PlaceRepository places;
    private final ServiceArea area;

    PlaceController(PlaceRepository places, ServiceArea area) {
        this.places = places;
        this.area = area;
    }

    @GetMapping("/api/places/nearest")
    List<NearbyPlace> nearest(@Valid GeoPoint at,
                              @RequestParam(defaultValue = "5") @Min(1) @Max(50) int k) {
        area.require(at);
        return places.nearest(at, k);
    }

    @GetMapping("/api/places/within")
    List<NearbyPlace> within(@Valid GeoPoint at,
                             @RequestParam(defaultValue = "500") @Min(1) @Max(5000) int radius,
                             @RequestParam(defaultValue = "50") @Min(1) @Max(200) int limit) {
        area.require(at);
        return places.within(at, radius, limit);
    }

    @GetMapping("/api/zones/at")
    List<Zone> zonesAt(@Valid GeoPoint at) {
        area.require(at);
        return places.zonesAt(at);
    }
}
