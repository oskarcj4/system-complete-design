package lab.pasarela.idem;

import java.util.UUID;

/** Qué hacer con una request según su Idempotency-Key. */
public sealed interface Begin {

    /** La clave es nuestra por 60 s: hay que ejecutar (o terminar) este pago. */
    record Run(UUID paymentId) implements Begin {
    }

    /** Ya se respondió: se repite la misma respuesta. */
    record Replay(int status, String body) implements Begin {
    }

    /** La misma clave con otro body. */
    record Mismatch() implements Begin {
    }

    /** Otra request con la misma clave está en curso. */
    record InProgress() implements Begin {
    }
}
