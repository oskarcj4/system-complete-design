package lab.recetas;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import java.io.IOException;
import java.util.List;
import lab.recetas.indice.Destinos;
import lab.recetas.indice.Indice;
import lab.recetas.indice.IndiceElastic;
import lab.recetas.indice.Relay;
import lab.recetas.receta.Receta;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.transaction.support.TransactionTemplate;

class RelayTest extends Integracion {

    @Autowired IndiceElastic indice;
    @Autowired Destinos destinos;
    @Autowired TransactionTemplate tx;

    @Test
    void guardarLaRecetaYSuEventoEsUnaSolaTransaccion() {
        assertThatThrownBy(() -> tx.executeWithoutResult(s -> {
            crear("Guiso", "lentejas");
            throw new IllegalStateException("la api muere antes del commit");
        })).isInstanceOf(IllegalStateException.class);
        assertThat(pendientes()).isZero();
        assertThat(jdbc.sql("SELECT count(*) FROM recetas").query(Long.class).single()).isZero();
    }

    @Test
    void conElasticsearchCaidoNoSeGastaNingunIntento() {
        crear("Guiso", "lentejas");
        Indice caido = (indices, lista) -> {
            throw new IOException("Connection refused");
        };
        Relay relayRoto = new Relay(jdbc, tx, recetas, destinos, caido, administrador, false, 200);
        assertThatThrownBy(relayRoto::unLote).isInstanceOf(java.io.UncheckedIOException.class);
        assertThat(pendientes()).isEqualTo(1);
        assertThat(jdbc.sql("SELECT max(intentos) FROM outbox_busqueda").query(Integer.class).single()).isZero();
    }

    @Test
    void unaVersionViejaQueLlegaTardeSeDescarta() throws IOException {
        long id = crear("Guiso", "lentejas");
        Receta v1 = recetas.buscar(id).orElseThrow();
        recetas.valorar(id);
        Receta v2 = recetas.buscar(id).orElseThrow();
        assertThat(indice.escribir(List.of("recetas-v1"), List.of(v2))).isEmpty();
        // La vieja llega después: 409 por dentro, y para el relay no es una falla.
        assertThat(indice.escribir(List.of("recetas-v1"), List.of(v1))).isEmpty();
        var doc = es.get(g -> g.index("recetas-v1").id(String.valueOf(id)), lab.recetas.indice.Documento.class);
        assertThat(doc.version()).isEqualTo(v2.version());
        assertThat(doc.source().valoraciones()).isEqualTo(1);
    }

    @Test
    void repetirElMismoEventoNoCambiaNada() throws IOException {
        long id = crear("Guiso", "lentejas");
        indexar();
        jdbc.sql("INSERT INTO outbox_busqueda (receta_id) VALUES (:id)").param("id", id).update();
        indexar();
        assertThat(pendientes()).isZero();
        assertThat(administrador.contar("recetas-v1")).isEqualTo(1);
    }

    @Test
    void unDocumentoRechazadoEsperaYDejaPasarAlResto() throws IOException {
        long malo = crear("Guiso", "lentejas");
        crear("Ensalada", "tomate");
        Indice rechaza = (indices, lista) -> java.util.Map.of(malo, "400 strict_dynamic_mapping_exception");
        new Relay(jdbc, tx, recetas, destinos, rechaza, administrador, false, 200).unLote();
        assertThat(pendientes()).isEqualTo(1);
        assertThat(jdbc.sql("SELECT intentos FROM outbox_busqueda").query(Integer.class).single()).isEqualTo(1);
    }
}
