package lab.recetas;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import java.io.IOException;
import lab.recetas.admin.Reindexador;
import lab.recetas.admin.Relleno;
import lab.recetas.indice.Destinos;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

class ReindexadoTest extends Integracion {

    @Autowired Reindexador reindexador;
    @Autowired Destinos destinos;

    @Test
    void loQueCambiaDuranteElReindexadoLlegaAlIndiceNuevo() throws Exception {
        long vieja = crear("Guiso", "lentejas");
        indexar();
        reindexador.construir("recetas-v2", "recetas-v2");
        // Escrituras entre el relleno y el cambio de alias.
        long nueva = crear("Ensalada", "tomate");
        recetas.borrar(vieja);
        indexar();
        reindexador.activar("recetas-v2");
        assertThat(es.get(g -> g.index("recetas").id(String.valueOf(nueva)), Object.class).found()).isTrue();
        var doc = es.get(g -> g.index("recetas").id(String.valueOf(vieja)), lab.recetas.indice.Documento.class);
        assertThat(doc.source().borrada()).isTrue();
    }

    @Test
    void unRellenoQueFallaNoDejaNadaAMedias() throws Exception {
        crear("Guiso", "lentejas");
        Relleno roto = indice -> {
            throw new IOException("se cortó la red a la mitad");
        };
        var conFalla = new Reindexador(administrador, destinos, roto);
        assertThatThrownBy(() -> conFalla.construir("recetas-v2", "recetas-v2")).isInstanceOf(IOException.class);
        assertThat(destinos.listo("recetas-v2")).isFalse();
        assertThat(es.indices().exists(e -> e.index("recetas-v2")).value()).isFalse();
        assertThatThrownBy(() -> reindexador.activar("recetas-v2")).isInstanceOf(IllegalStateException.class);
    }

    @Test
    void volverAtrasEsActivarElAnterior() throws Exception {
        crear("Guiso", "lentejas");
        indexar();
        reindexador.construir("recetas-v2", "recetas-v2");
        reindexador.activar("recetas-v2");
        reindexador.activar("recetas-v1");
        assertThat(administrador.activo("recetas-v1")).isTrue();
        assertThatThrownBy(() -> reindexador.retirar("recetas-v1")).isInstanceOf(IllegalStateException.class);
    }

    @Test
    void elMappingEstrictoRechazaUnCampoQueNadieDeclaro() {
        assertThatThrownBy(() -> es.index(i -> i.index("recetas-v1").id("999")
                .document(java.util.Map.of("id", 999, "calorias", 300))))
                .hasMessageContaining("strict_dynamic_mapping_exception");
    }
}
