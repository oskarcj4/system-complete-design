package lab.pasarela.signing;

import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.security.MessageDigest;
import java.util.HexFormat;

import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

/**
 * El header Pasarela-Signature: t=(segundos unix),v1=(HMAC-SHA256 en hexadecimal de "t.body").
 * El mismo esquema que usa Stripe. La pasarela firma con esto y la tienda verifica con esto.
 */
public final class WebhookSignature {

    private WebhookSignature() {
    }

    public static String header(String secret, long timestamp, String body) {
        return "t=" + timestamp + ",v1=" + hmac(secret, timestamp + "." + body);
    }

    public static boolean verify(String secret, String header, String body, long now, long toleranceSeconds) {
        if (header == null) {
            return false;
        }
        String t = null;
        String v1 = null;
        for (String part : header.split(",")) {
            if (part.startsWith("t=")) {
                t = part.substring(2);
            } else if (part.startsWith("v1=")) {
                v1 = part.substring(3);
            }
        }
        if (t == null || v1 == null || !t.matches("[0-9]{1,12}")) {
            return false;
        }
        long timestamp = Long.parseLong(t);
        if (Math.abs(now - timestamp) > toleranceSeconds) {
            return false;       // una captura vieja reenviada
        }
        // isEqual recorre todo aunque difiera en el primer byte: el tiempo no delata cuántos acertaste.
        return MessageDigest.isEqual(
                hmac(secret, timestamp + "." + body).getBytes(StandardCharsets.US_ASCII),
                v1.getBytes(StandardCharsets.UTF_8));
    }

    private static String hmac(String secret, String message) {
        try {
            Mac mac = Mac.getInstance("HmacSHA256");
            mac.init(new SecretKeySpec(secret.getBytes(StandardCharsets.UTF_8), "HmacSHA256"));
            return HexFormat.of().formatHex(mac.doFinal(message.getBytes(StandardCharsets.UTF_8)));
        } catch (GeneralSecurityException e) {
            throw new IllegalStateException(e);
        }
    }
}
