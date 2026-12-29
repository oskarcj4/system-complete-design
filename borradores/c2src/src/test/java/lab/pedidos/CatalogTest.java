package lab.pedidos;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.user;

import org.junit.jupiter.api.Test;
import org.springframework.http.MediaType;

class CatalogTest extends IntegrationTest {

    private String search(String q) throws Exception {
        return mvc.get().uri("/dishes").param("q", q).with(user("ana").roles("CUSTOMER")).exchange()
                .getResponse().getContentAsString();
    }

    @Test
    void findsByPartOfTheName() throws Exception {
        assertThat(search("piz")).contains("Pizza margarita", "Pizza de pepperoni").doesNotContain("Tacos");
        // El comodín se busca como texto: no devuelve todo el menú.
        assertThat(search("%")).isEqualTo("[]");
    }

    @Test
    void servesFromCacheUntilTheMenuVersionChanges() throws Exception {
        assertThat(search("margarita")).contains("6500");

        // Un cambio por fuera de la api no invalida: la caché sigue con el precio viejo.
        jdbc.sql("UPDATE dishes SET price_cents = 7000 WHERE id = :id").param("id", pizza()).update();
        assertThat(search("margarita")).contains("6500");

        // Cambiar por la api sube la versión del menú y la clave vieja deja de leerse.
        assertThat(mvc.patch().uri("/dishes/admin/{id}", pizza()).with(user("rita").roles("RESTAURANT"))
                .header("X-Requested-With", "test").contentType(MediaType.APPLICATION_JSON)
                .content("{\"priceCents\": 7200}").exchange()).hasStatusOk();
        assertThat(search("margarita")).contains("7200");
    }

    @Test
    void aCustomerCannotChangeTheMenu() {
        assertThat(mvc.patch().uri("/dishes/admin/{id}", pizza()).with(user("ana").roles("CUSTOMER"))
                .header("X-Requested-With", "test").contentType(MediaType.APPLICATION_JSON)
                .content("{\"priceCents\": 1}").exchange()).hasStatus(403);
    }

    @Test
    void aWriteWithoutTheCustomHeaderIsRejected() {
        assertThat(mvc.post().uri("/orders").with(user("ana").roles("CUSTOMER"))
                .contentType(MediaType.APPLICATION_JSON).content("{}").exchange()).hasStatus(403);
    }
}
