package lab.encargos;

/** El trabajo en sí, aparte para que las pruebas pongan el suyo. */
public interface Tarea {
    void hacer(Encargo encargo) throws InterruptedException;
}
