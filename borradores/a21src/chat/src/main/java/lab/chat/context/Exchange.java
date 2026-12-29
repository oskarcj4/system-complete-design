package lab.chat.context;

/** Una pregunta con su respuesta: la ventana nunca parte este par. */
public record Exchange(long assistantId, String question, String answer) {
}
