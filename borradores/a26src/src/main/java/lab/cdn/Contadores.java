package lab.cdn;

import java.util.concurrent.atomic.LongAdder;
import org.springframework.stereotype.Component;

/** Lo que llegó de verdad al origen. Es la prueba de que la caché trabaja. */
@Component
public class Contadores {

    private final LongAdder peticiones = new LongAdder();
    private final LongAdder renders = new LongAdder();

    public void peticion() {
        peticiones.increment();
    }

    public void render() {
        renders.increment();
    }

    public long peticiones() {
        return peticiones.sum();
    }

    public long renders() {
        return renders.sum();
    }

    public void reiniciar() {
        peticiones.reset();
        renders.reset();
    }
}
