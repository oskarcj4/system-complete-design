package lab.banco.banco;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import lab.banco.generacion.FalloGeneracion;
import lab.banco.generacion.Generador;
import lab.banco.generacion.Medicion;
import lab.banco.generacion.Pedido;
import org.springframework.stereotype.Service;

/** La versión tradicional: una generación después de la otra. */
@Service
public class BancoService {

    private final Generador generador;

    public BancoService(Generador generador) {
        this.generador = generador;
    }

    public Resumen correr(Corrida corrida) {
        var pedido = new Pedido(corrida.modelo(), corrida.prompt(), corrida.maxTokens(), null, corrida.sinCache());
        List<Medicion> ok = new ArrayList<>();
        Map<String, Integer> fallos = new TreeMap<>();
        long inicio = System.nanoTime();
        for (int i = 0; i < corrida.repeticiones(); i++) {
            try {
                ok.add(generador.generar(pedido));
            } catch (FalloGeneracion e) {
                // Un fallo se cuenta y la corrida sigue: también es un resultado de la medición.
                fallos.merge(e.tipo().name(), 1, Integer::sum);
            }
        }
        long duracion = (System.nanoTime() - inicio) / 1_000_000;
        return Resumen.de(corrida.modelo(), corrida.repeticiones(), ok, fallos, duracion);
    }
}
