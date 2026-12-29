package lab.cdn;

import static org.assertj.core.api.Assertions.assertThat;

import org.junit.jupiter.api.Test;

class CondicionalTest {

    private static final String ETAG = "\"f1-v1-w320\"";

    @Test
    void comparaDebilYPorLista() {
        assertThat(Condicional.coincide(ETAG, ETAG)).isTrue();
        assertThat(Condicional.coincide("W/" + ETAG, ETAG)).isTrue();
        assertThat(Condicional.coincide("\"otro\", " + ETAG, ETAG)).isTrue();
        assertThat(Condicional.coincide("*", ETAG)).isTrue();
    }

    @Test
    void sinCabeceraOConOtraNoCoincide() {
        assertThat(Condicional.coincide(null, ETAG)).isFalse();
        assertThat(Condicional.coincide("\"f1-v2-w320\"", ETAG)).isFalse();
    }
}
