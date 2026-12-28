package lab.pasarela;

import static org.assertj.core.api.Assertions.assertThat;

import org.junit.jupiter.api.Test;

import lab.pasarela.signing.WebhookSignature;

class SignatureTest {

    private static final String SECRET = "secreto-de-prueba-de-al-menos-32-caracteres";
    private final String header = WebhookSignature.header(SECRET, 1_000, "{\"a\":1}");

    @Test
    void aceptaLaFirmaCorrecta() {
        assertThat(WebhookSignature.verify(SECRET, header, "{\"a\":1}", 1_100, 300)).isTrue();
    }

    @Test
    void rechazaUnBodyCambiadoOtroSecretoOUnaCapturaVieja() {
        assertThat(WebhookSignature.verify(SECRET, header, "{\"a\":2}", 1_100, 300)).isFalse();
        assertThat(WebhookSignature.verify(SECRET + "x", header, "{\"a\":1}", 1_100, 300)).isFalse();
        assertThat(WebhookSignature.verify(SECRET, header, "{\"a\":1}", 1_301, 300)).isFalse();
        assertThat(WebhookSignature.verify(SECRET, "v1=00", "{\"a\":1}", 1_100, 300)).isFalse();
        assertThat(WebhookSignature.verify(SECRET, null, "{\"a\":1}", 1_100, 300)).isFalse();
    }
}
