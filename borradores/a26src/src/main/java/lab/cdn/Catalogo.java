package lab.cdn;

import java.util.List;
import java.util.Optional;
import java.util.concurrent.ConcurrentHashMap;
import java.util.stream.IntStream;
import org.springframework.stereotype.Component;

/** Ocho fotos en memoria. Al reiniciar el origen, todas vuelven a la versión 1. */
@Component
public class Catalogo {

    public static final int TOTAL = 8;

    private final ConcurrentHashMap<Integer, Foto> fotos = new ConcurrentHashMap<>();

    public Catalogo() {
        IntStream.rangeClosed(1, TOTAL).forEach(id -> fotos.put(id, new Foto(id, 1)));
    }

    public Optional<Foto> buscar(int id) {
        return Optional.ofNullable(fotos.get(id));
    }

    public List<Foto> todas() {
        return IntStream.rangeClosed(1, TOTAL).mapToObj(fotos::get).toList();
    }

    public Optional<Foto> reemplazar(int id) {
        return Optional.ofNullable(
                fotos.computeIfPresent(id, (k, f) -> new Foto(k, f.version() + 1)));
    }
}
