package lab.cuotas.hilos;

/** Un saldo en la memoria del proceso. Sin recarga: aquí solo importa la carrera. */
public interface Balance {
  /** Cobra si alcanza. */
  boolean reserve(int cost);

  void refund(int units);

  int remaining();
}
