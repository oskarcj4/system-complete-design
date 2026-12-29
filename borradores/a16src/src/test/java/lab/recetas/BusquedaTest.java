package lab.recetas;

import static org.assertj.core.api.Assertions.assertThat;

import java.io.IOException;
import lab.recetas.busqueda.Acierto;
import lab.recetas.busqueda.BuscadorElastic;
import lab.recetas.busqueda.BuscadorPostgres;
import lab.recetas.busqueda.Filtros;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

class BusquedaTest extends Integracion {

    @Autowired BuscadorPostgres pg;
    @Autowired BuscadorElastic elastic;

    private static Filtros de(String q) {
        return new Filtros(q, null, null, 10);
    }

    @Test
    void losDosMotoresIgnoranAcentosYPlurales() throws IOException {
        long id = crear("Sopa de limón", "limones", "caldo");
        indexar();
        assertThat(pg.buscar(de("limon"))).extracting(Acierto::id).contains(id);
        assertThat(elastic.buscar(de("limon"))).extracting(Acierto::id).contains(id);
    }

    @Test
    void unaErrataSeEncuentraPorTrigramasYPorDistanciaDeEdicion() throws IOException {
        long id = crear("Torta de zanahoria", "harina", "huevos");
        indexar();
        assertThat(pg.buscar(de("zanahorria"))).extracting(Acierto::id).contains(id);
        assertThat(elastic.buscar(de("zanahorria"))).extracting(Acierto::id).contains(id);
    }

    @Test
    void unaRecetaBorradaDesapareceDeLosDos() throws IOException {
        long id = crear("Tarta de manzana", "manzanas");
        indexar();
        recetas.borrar(id);
        indexar();
        assertThat(pg.buscar(de("manzana"))).isEmpty();
        assertThat(elastic.buscar(de("manzana"))).isEmpty();
    }

    @Test
    void elAutocompletadoCompletaLaUltimaPalabra() throws IOException {
        crear("Milanesas de berenjena", "berenjena");
        indexar();
        assertThat(pg.sugerir("milanesas de ber")).containsExactly("Milanesas de berenjena");
        assertThat(elastic.sugerir("milanesas de ber")).containsExactly("Milanesas de berenjena");
    }

    @Test
    void losSinonimosLleganConElSegundoMapping() throws Exception {
        long id = crear("Puré de patata", "patata", "leche");
        indexar();
        assertThat(elastic.buscar(de("papa"))).extracting(Acierto::id).doesNotContain(id);
        reindexador.construir("recetas-v2", "recetas-v2");
        reindexador.activar("recetas-v2");
        assertThat(elastic.buscar(de("papa"))).extracting(Acierto::id).contains(id);
    }

    @Autowired lab.recetas.admin.Reindexador reindexador;
}
