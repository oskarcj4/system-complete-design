package lab.cerca.history;

import java.time.Instant;

import lab.cerca.geo.GeoPoint;

/** Una posición ya aceptada. La hora la pone el servidor al recibirla. */
public record Position(int driverId, GeoPoint at, Instant recordedAt) {
}
