package lab.twitter.ids;

/** El reloj quedó detrás del último milisegundo usado: emitir un id ahora podría repetirlo. */
public class ClockBackwardsException extends RuntimeException {

    public ClockBackwardsException(long behindMs) {
        super("el reloj está " + behindMs + " ms atrás del último id emitido");
    }
}
