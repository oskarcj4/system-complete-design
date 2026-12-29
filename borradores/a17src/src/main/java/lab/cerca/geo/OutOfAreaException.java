package lab.cerca.geo;

public class OutOfAreaException extends RuntimeException {

    public OutOfAreaException(GeoPoint p) {
        super("(lat " + p.lat() + ", lon " + p.lon() + ") cae fuera de la zona de servicio");
    }
}
