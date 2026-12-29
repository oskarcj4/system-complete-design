package lab.recetas;

import static org.assertj.core.api.Assertions.assertThat;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.test.web.servlet.assertj.MockMvcTester;

class BusquedaHttpTest extends Integracion {

    @Autowired MockMvcTester http;

    @Test
    void sinElIndiceLaBusquedaCaeAPostgres() throws Exception {
        crear("Guiso de lentejas", "lentejas");
        administrador.borrar("recetas-v1");
        assertThat(http.get().uri("/buscar?q=lentejas")).hasStatusOk()
                .bodyJson().extractingPath("$.degradado").isEqualTo(true);
        assertThat(http.get().uri("/buscar?q=lentejas&motor=es")).hasStatus(503);
    }

    @Test
    void elTamanoTieneTopeYElAdminPideToken() {
        assertThat(http.get().uri("/buscar?q=a&size=5000")).hasStatus(400);
        assertThat(http.get().uri("/admin/estado")).hasStatus(401);
        assertThat(http.get().uri("/admin/estado").header("X-Admin-Token", "prueba")).hasStatusOk();
    }
}
