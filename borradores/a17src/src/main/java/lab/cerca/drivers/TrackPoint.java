package lab.cerca.drivers;

import java.time.OffsetDateTime;

public record TrackPoint(double lat, double lon, OffsetDateTime recordedAt) {
}
