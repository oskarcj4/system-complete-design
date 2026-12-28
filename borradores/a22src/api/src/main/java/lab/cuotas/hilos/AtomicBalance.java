package lab.cuotas.hilos;

import java.util.concurrent.atomic.AtomicInteger;

/** Mirar y cobrar en una sola operación: si el saldo cambió en el medio, se vuelve a mirar. */
public class AtomicBalance implements Balance {
  private final AtomicInteger tokens;

  public AtomicBalance(int capacity) {
    tokens = new AtomicInteger(capacity);
  }

  @Override
  public boolean reserve(int cost) {
    while (true) {
      int seen = tokens.get();
      if (seen < cost) {
        return false;
      }
      if (tokens.compareAndSet(seen, seen - cost)) {
        return true;
      }
    }
  }

  @Override
  public void refund(int units) {
    tokens.addAndGet(units);
  }

  @Override
  public int remaining() {
    return tokens.get();
  }
}
