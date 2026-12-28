package lab.pasarela.payment;

import java.util.Locale;

/** Los estados de un pago. Qué transición vale lo decide el trigger payments_guard de la base. */
public enum PaymentStatus {
    PENDING, UNKNOWN, SUCCEEDED, FAILED, REFUNDED;

    /** Todavía no se sabe cómo terminó. */
    public boolean open() {
        return this == PENDING || this == UNKNOWN;
    }

    public String db() {
        return name().toLowerCase(Locale.ROOT);
    }

    public static PaymentStatus fromDb(String value) {
        return valueOf(value.toUpperCase(Locale.ROOT));
    }
}
