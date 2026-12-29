package lab.cuotas.hilos;

/**
 * MAL a propósito: mira y después escribe. Entre las dos cosas otro hilo mira el mismo saldo.
 * La pausa entra por el constructor para que la prueba fuerce el cruce en lugar de esperar suerte.
 */
public class NaiveBalance implements Balance {
  private final Runnable betweenReadAndWrite;
  private volatile int tokens;

  public NaiveBalance(int capacity, Runnable betweenReadAndWrite) {
    this.tokens = capacity;
    this.betweenReadAndWrite = betweenReadAndWrite;
  }

  @Override
  public boolean reserve(int cost) {
    int seen = tokens;
    if (seen < cost) {
      return false;
    }
    betweenReadAndWrite.run();
    tokens = seen - cost;
    return true;
  }

  @Override
  public void refund(int units) {
    tokens = tokens + units;
  }

  @Override
  public int remaining() {
    return tokens;
  }
}
