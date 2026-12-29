package lab.chat.store;

/** Qué pasó al intentar abrir un turno. */
public sealed interface BeginResult {

    /** Turno nuevo: hay que generar. */
    record Started(long userId, long assistantId) implements BeginResult {
    }

    /** Esa Idempotency-Key ya entró: aquí está lo que se guardó la primera vez. */
    record Duplicate(MessageRow user, MessageRow assistant) implements BeginResult {
    }

    /** Otra respuesta se está generando en esta conversación. */
    record Busy() implements BeginResult {
    }
}
