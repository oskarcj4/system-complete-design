package lab.pedidos.files;

import static org.assertj.core.api.Assertions.assertThat;

import java.net.URI;
import java.time.Clock;
import java.time.Duration;
import java.time.Instant;
import java.time.ZoneOffset;

import org.junit.jupiter.api.Test;

import lab.pedidos.AppProps;

/** Sin contenedores: firmar y verificar es pura cuenta. */
class SignedUrlsTest {

    private static final Instant NOW = Instant.parse("2026-01-01T12:00:00Z");

    private static SignedUrls at(Instant instant) {
        var files = new AppProps.Files("una-clave-de-prueba", "http://files", "x", Duration.ofMinutes(5),
                Duration.ofMinutes(15), 1000);
        var props = new AppProps("t", "p", "http://app", false, null, files, null, null);
        return new SignedUrls(props, Clock.fixed(instant, ZoneOffset.UTC));
    }

    @Test
    void aSignatureOnlyServesWhatItWasMadeFor() {
        SignedUrls urls = at(NOW);
        String url = urls.url("PUT", "dish-1-abcdef01.jpg", Duration.ofMinutes(5));
        String query = URI.create(url).getQuery();
        long exp = Long.parseLong(query.split("&")[0].substring(4));
        String sig = query.split("&")[1].substring(4);

        assertThat(urls.valid("PUT", "dish-1-abcdef01.jpg", exp, sig)).isTrue();
        assertThat(urls.valid("GET", "dish-1-abcdef01.jpg", exp, sig)).isFalse();
        assertThat(urls.valid("PUT", "dish-2-abcdef01.jpg", exp, sig)).isFalse();
        assertThat(urls.valid("PUT", "dish-1-abcdef01.jpg", exp + 60, sig)).isFalse();
        assertThat(at(NOW.plusSeconds(301)).valid("PUT", "dish-1-abcdef01.jpg", exp, sig)).isFalse();
    }
}
