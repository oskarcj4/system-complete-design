package lab.banco.banco;

import java.util.List;

/** Percentil por rango más cercano: el valor en la posición techo(p/100 × n) de la lista ordenada. */
public final class Estadistica {

    private Estadistica() {
    }

    public static double percentil(List<? extends Number> valores, int p) {
        if (valores.isEmpty()) {
            return 0;
        }
        double[] orden = valores.stream().mapToDouble(Number::doubleValue).sorted().toArray();
        int posicion = (int) Math.ceil(p / 100.0 * orden.length);
        return orden[Math.max(posicion, 1) - 1];
    }
}
