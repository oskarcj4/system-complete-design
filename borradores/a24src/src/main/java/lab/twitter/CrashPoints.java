package lab.twitter;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/**
 * Los experimentos de caídas. Si existe /tmp/detener-&lt;punto&gt;, el proceso borra el archivo y muere ahí mismo,
 * sin apagarse en orden, como si se cortara la luz. El archivo se crea desde afuera, con touch.
 */
public final class CrashPoints {

    private static final Logger log = LoggerFactory.getLogger(CrashPoints.class);

    private CrashPoints() {
    }

    public static void haltIfAsked(String point) {
        Path flag = Path.of(System.getProperty("java.io.tmpdir"), "detener-" + point);
        try {
            if (Files.deleteIfExists(flag)) {
                log.error("Encontré {}: me detengo aquí", flag);
                Runtime.getRuntime().halt(1);
            }
        } catch (IOException e) {
            log.warn("No pude revisar {}: {}", flag, e.getMessage());
        }
    }
}
