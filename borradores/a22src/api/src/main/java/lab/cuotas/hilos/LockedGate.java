package lab.cuotas.hilos;

import java.util.concurrent.Semaphore;
import java.util.concurrent.locks.ReentrantLock;
import java.util.function.IntSupplier;

/**
 * MAL a propósito: espera el turno sin soltar el lock de las cuentas. El que tiene el turno
 * necesita ese lock para reconciliar, así que ninguno de los dos avanza.
 */
public class LockedGate {
  private final ReentrantLock accounts = new ReentrantLock();
  private final Semaphore turn = new Semaphore(1);
  private int tokens;

  public LockedGate(int capacity) {
    tokens = capacity;
  }

  public void run(int cost, IntSupplier generation) throws InterruptedException {
    accounts.lockInterruptibly();
    try {
      tokens -= cost;
      turn.acquire(); // aquí se queda el segundo, con accounts tomado
    } finally {
      accounts.unlock();
    }
    try {
      int actual = generation.getAsInt();
      accounts.lockInterruptibly(); // y aquí se queda el primero
      try {
        tokens += cost - actual;
      } finally {
        accounts.unlock();
      }
    } finally {
      turn.release();
    }
  }
}
