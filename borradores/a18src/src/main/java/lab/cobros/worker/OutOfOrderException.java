package lab.cobros.worker;

import lab.cobros.Event;

/** Falta un evento anterior de este cliente: se reintenta más tarde. */
public class OutOfOrderException extends RuntimeException {

    OutOfOrderException(Event event, long applied) {
        super("llegó la versión " + event.version() + " y la última aplicada es la " + applied);
    }
}
