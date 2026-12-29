package lab.cuotas;

/** El modelo, detrás de una interfaz para que las pruebas usen uno falso. */
public interface ModelClient {
  Reply generate(String model, String prompt, int maxTokens);

  record Reply(String text, int inputTokens, int outputTokens) {
  }

  class ModelException extends RuntimeException {
    public ModelException(String message, Throwable cause) {
      super(message, cause);
    }
  }
}
