package lab.banco.generacion;

/** Un fallo ya clasificado: el controlador lo convierte en un estado HTTP sin mirar la causa. */
public class FalloGeneracion extends RuntimeException {

    public enum Tipo {
        COLA_LLENA(503), SIN_MEMORIA(503), MOTOR_CAIDO(503), PLAZO(504), MODELO_NO_ESTA(404), MOTOR(502);

        private final int estado;

        Tipo(int estado) {
            this.estado = estado;
        }

        public int estado() {
            return estado;
        }
    }

    private final Tipo tipo;

    public FalloGeneracion(Tipo tipo, String detalle, Throwable causa) {
        super(detalle, causa);
        this.tipo = tipo;
    }

    public Tipo tipo() {
        return tipo;
    }
}
