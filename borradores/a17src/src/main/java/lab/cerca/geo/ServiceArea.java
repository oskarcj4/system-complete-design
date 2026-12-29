package lab.cerca.geo;

import lab.cerca.AppProps;
import org.springframework.stereotype.Component;

/** La única defensa contra las coordenadas invertidas: en el planeta, casi siempre son válidas. */
@Component
public class ServiceArea {

    private final AppProps.Area area;

    ServiceArea(AppProps props) {
        this.area = props.area();
    }

    public void require(GeoPoint p) {
        if (area.check() && !contains(p)) {
            throw new OutOfAreaException(p);
        }
    }

    boolean contains(GeoPoint p) {
        return p.lat() >= area.minLat() && p.lat() <= area.maxLat()
                && p.lon() >= area.minLon() && p.lon() <= area.maxLon();
    }
}
