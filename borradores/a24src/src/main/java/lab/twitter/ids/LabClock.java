package lab.twitter.ids;

import java.util.concurrent.atomic.AtomicLong;

import org.springframework.stereotype.Component;

/** El reloj del generador. El laboratorio le puede restar milisegundos sin tocar el reloj del sistema. */
@Component
public class LabClock {

    private final AtomicLong offsetMs = new AtomicLong();

    public long millis() {
        return System.currentTimeMillis() + offsetMs.get();
    }

    public void offset(long ms) {
        offsetMs.set(ms);
    }
}
