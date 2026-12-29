package lab.banco.banco;

import java.util.List;
import java.util.Map;
import lab.banco.generacion.Medicion;

/**
 * El resultado de una corrida. tokensPorSegundoTotal divide todos los tokens generados por la duración de la
 * corrida entera: es el throughput. tokensPorSegundoP50 es lo que ve una sola petición.
 */
public record Resumen(
        String modelo,
        int pedidas,
        int terminadas,
        Map<String, Integer> fallos,
        long duracionMs,
        double ttftP50Ms,
        double ttftP95Ms,
        double totalP95Ms,
        double tokensPorSegundoP50,
        double tokensPorSegundoTotal) {

    public static Resumen de(String modelo, int pedidas, List<Medicion> ok, Map<String, Integer> fallos,
            long duracionMs) {
        long tokens = ok.stream().mapToLong(Medicion::tokensSalida).sum();
        double total = duracionMs == 0 ? 0 : tokens / (duracionMs / 1000.0);
        return new Resumen(modelo, pedidas, ok.size(), fallos, duracionMs,
                Estadistica.percentil(ok.stream().map(Medicion::ttftMs).toList(), 50),
                Estadistica.percentil(ok.stream().map(Medicion::ttftMs).toList(), 95),
                Estadistica.percentil(ok.stream().map(Medicion::totalMs).toList(), 95),
                Estadistica.percentil(ok.stream().map(Medicion::tokensPorSegundo).toList(), 50),
                Math.round(total * 10) / 10.0);
    }
}
