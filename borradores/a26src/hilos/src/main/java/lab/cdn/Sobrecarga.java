package lab.cdn;

/** No hay sitio ahora. Se traduce a 503 para que la CDN sirva la copia vencida. */
public class Sobrecarga extends RuntimeException {

    public Sobrecarga(String motivo) {
        super(motivo);
    }
}
