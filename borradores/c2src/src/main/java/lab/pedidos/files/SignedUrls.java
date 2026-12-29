package lab.pedidos.files;

import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.security.MessageDigest;
import java.time.Clock;
import java.time.Duration;
import java.util.HexFormat;

import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

import org.springframework.stereotype.Component;

import lab.pedidos.AppProps;

/**
 * URLs que valen por sí solas: método, archivo y vencimiento, firmados con HMAC-SHA256. La api firma y el
 * almacén verifica con la misma clave, sin preguntarse nada. Es la idea de las URLs prefirmadas de S3 (M09),
 * reducida a lo mínimo.
 */
@Component
public class SignedUrls {

    private final AppProps props;
    private final Clock clock;

    public SignedUrls(AppProps props, Clock clock) {
        this.props = props;
        this.clock = clock;
    }

    public String url(String method, String key, Duration ttl) {
        long expires = clock.instant().plus(ttl).getEpochSecond();
        return props.files().publicUrl() + "/files/" + key + "?exp=" + expires + "&sig=" + sign(method, key, expires);
    }

    public boolean valid(String method, String key, long expires, String signature) {
        if (clock.instant().getEpochSecond() >= expires) {
            return false;
        }
        // Comparación en tiempo constante: cuánto tarda no dice cuántos caracteres acertó quien adivina.
        return MessageDigest.isEqual(sign(method, key, expires).getBytes(StandardCharsets.US_ASCII),
                signature.getBytes(StandardCharsets.US_ASCII));
    }

    private String sign(String method, String key, long expires) {
        try {
            Mac mac = Mac.getInstance("HmacSHA256");
            mac.init(new SecretKeySpec(props.files().signingKey().getBytes(StandardCharsets.UTF_8), "HmacSHA256"));
            String message = method + "\n" + key + "\n" + expires;
            return HexFormat.of().formatHex(mac.doFinal(message.getBytes(StandardCharsets.UTF_8)));
        } catch (GeneralSecurityException e) {
            throw new IllegalStateException(e);
        }
    }
}
