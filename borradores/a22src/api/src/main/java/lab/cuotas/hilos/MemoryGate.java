package lab.cuotas.hilos;

import java.time.Duration;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ConcurrentLinkedDeque;
import java.util.concurrent.Semaphore;
import java.util.concurrent.TimeUnit;
import java.util.function.IntSupplier;

/** La puerta entera en un proceso: reservar, esperar turno, generar y reconciliar. */
public class MemoryGate {
  private final Balance balance;
  private final Duration queueWait;
  private final Semaphore turn = new Semaphore(1, true); // justo: se atiende en orden de llegada
  private final Set<String> active = ConcurrentHashMap.newKeySet();
  private final ConcurrentLinkedDeque<String> waiting = new ConcurrentLinkedDeque<>();

  public MemoryGate(Balance balance, Duration queueWait) {
    this.balance = balance;
    this.queueWait = queueWait;
  }

  /** generation devuelve lo que costó de verdad. Bloquea al que llama: va en un hilo virtual. */
  public Outcome run(String user, int cost, IntSupplier generation) throws InterruptedException {
    if (!active.add(user)) {
      return Outcome.BUSY;
    }
    try {
      if (!balance.reserve(cost)) {
        return Outcome.NO_QUOTA;
      }
      int actual = 0;
      boolean started = false;
      try {
        waiting.add(user);
        started = turn.tryAcquire(queueWait.toMillis(), TimeUnit.MILLISECONDS);
        waiting.remove(user);
        if (!started) {
          return Outcome.TIMEOUT;
        }
        actual = generation.getAsInt();
        return Outcome.DONE;
      } finally {
        // Corre siempre: interrupción, timeout o excepción del modelo devuelven la reserva.
        waiting.remove(user);
        if (started) {
          turn.release();
        }
        balance.refund(cost - actual);
      }
    } finally {
      active.remove(user);
    }
  }

  /** 1 es el siguiente. 0 si no está esperando. */
  public int position(String user) {
    int i = 1;
    for (String u : waiting) {
      if (u.equals(user)) {
        return i;
      }
      i++;
    }
    return 0;
  }

  public enum Outcome { DONE, BUSY, NO_QUOTA, TIMEOUT }
}
