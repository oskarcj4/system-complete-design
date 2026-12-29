package lab.cerca;

import java.time.Clock;
import java.time.Duration;
import java.time.Instant;
import java.time.ZoneId;
import java.time.ZoneOffset;

/** Un reloj que solo avanza cuando la prueba lo dice. */
public class MutableClock extends Clock {

    private static final Instant START = Instant.parse("2026-01-15T12:00:00Z");

    private volatile Instant now = START;

    public void advance(Duration d) {
        now = now.plus(d);
    }

    public void reset() {
        now = START;
    }

    @Override
    public Instant instant() {
        return now;
    }

    @Override
    public ZoneId getZone() {
        return ZoneOffset.UTC;
    }

    @Override
    public Clock withZone(ZoneId zone) {
        return this;
    }
}
