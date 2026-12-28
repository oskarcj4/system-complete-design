package lab.pasarela.provider;

public class ProviderException extends RuntimeException {

    public enum Kind {
        /** No sabemos si el cobro ocurrió (timeout, conexión cortada, 5xx). */
        UNKNOWN,
        /** Stripe pide que esperemos (429): no hizo nada. */
        BUSY,
        /** Stripe rechazó la request: no hizo nada y repetirla no sirve. */
        REJECTED,
        /** Nuestra clave está mal o le falta un permiso. */
        CONFIG
    }

    private final Kind kind;

    public ProviderException(Kind kind, String message, Throwable cause) {
        super(message, cause);
        this.kind = kind;
    }

    public Kind kind() {
        return kind;
    }
}
