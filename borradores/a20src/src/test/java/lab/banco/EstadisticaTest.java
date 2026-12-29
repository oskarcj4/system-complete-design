package lab.banco;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.List;
import java.util.stream.IntStream;
import lab.banco.banco.Estadistica;
import org.junit.jupiter.api.Test;

class EstadisticaTest {

    @Test
    void percentilPorRangoMasCercano() {
        List<Integer> del1al20 = IntStream.rangeClosed(1, 20).boxed().toList();

        assertThat(Estadistica.percentil(del1al20, 50)).isEqualTo(10);
        assertThat(Estadistica.percentil(del1al20, 95)).isEqualTo(19);
        assertThat(Estadistica.percentil(List.of(7), 95)).isEqualTo(7);
        assertThat(Estadistica.percentil(List.of(), 50)).isZero();
    }
}
