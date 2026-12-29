package lab.banco.web;

import jakarta.validation.Valid;
import java.util.Map;
import lab.banco.banco.BancoService;
import lab.banco.banco.Corrida;
import lab.banco.banco.Resumen;
import lab.banco.generacion.Generador;
import lab.banco.generacion.Medicion;
import lab.banco.generacion.Pedido;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api")
public class GeneracionController {

    private final Generador generador;
    private final BancoService banco;

    public GeneracionController(Generador generador, BancoService banco) {
        this.generador = generador;
        this.banco = banco;
    }

    @PostMapping("/generar")
    public Medicion generar(@Valid @RequestBody Pedido pedido) {
        return generador.generar(pedido);
    }

    @PostMapping("/banco")
    public Resumen banco(@Valid @RequestBody Corrida corrida) {
        return banco.correr(corrida);
    }

    @GetMapping("/salud")
    public Map<String, String> salud() {
        return Map.of("estado", "arriba");
    }
}
