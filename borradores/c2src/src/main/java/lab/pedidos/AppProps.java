package lab.pedidos;

import java.time.Duration;

import org.springframework.boot.context.properties.ConfigurationProperties;

/** Todo lo que se lee de application.yaml bajo "app", con sus tipos. */
@ConfigurationProperties("app")
public record AppProps(String instance, String labPassword, String publicUrl, boolean background,
                       Catalog catalog, Files files, Dispatch dispatch, Payments payments) {

    /** Sin .env, Compose pasa los dos secretos vacíos: la aplicación no arranca con eso. */
    public AppProps {
        if (labPassword == null || labPassword.isBlank() || files == null || files.signingKey() == null
                || files.signingKey().isBlank()) {
            throw new IllegalStateException("Faltan LAB_PASSWORD o FILES_SIGNING_KEY: copia .env.example como .env");
        }
    }

    public record Catalog(Duration cacheTtl) {
    }

    public record Files(String signingKey, String publicUrl, String root, Duration uploadTtl, Duration readTtl,
                        int maxBytes) {
    }

    public record Dispatch(double restaurantLat, double restaurantLon, double radiusKm, int candidates,
                           Duration staleAfter, boolean parallel, int maxConcurrent) {
    }

    public record Payments(Duration reconcileAfter) {
    }
}
