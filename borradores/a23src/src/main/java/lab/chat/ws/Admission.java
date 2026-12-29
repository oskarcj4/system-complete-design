package lab.chat.ws;

import java.util.Map;
import java.util.concurrent.ThreadLocalRandom;
import java.util.regex.Pattern;

import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.server.ServerHttpRequest;
import org.springframework.http.server.ServerHttpResponse;
import org.springframework.stereotype.Component;
import org.springframework.web.socket.WebSocketHandler;
import org.springframework.web.socket.server.HandshakeInterceptor;
import org.springframework.web.util.UriComponentsBuilder;

import lab.chat.AppProps;

/**
 * Antes de aceptar el upgrade: quién eres y si queda cupo este segundo.
 * La identidad por query es del laboratorio: cualquiera puede decir que es cualquiera.
 */
@Component
public class Admission implements HandshakeInterceptor {

    public static final Pattern USER = Pattern.compile("[a-z0-9_-]{1,32}");

    private final int perSecond;
    private double tokens;
    private long refilledNanos = System.nanoTime();

    public Admission(AppProps props) {
        this.perSecond = props.admissionPerSecond();
        this.tokens = perSecond;
    }

    /** Token bucket: se rellena perSecond por segundo y guarda como mucho un segundo de ráfaga. */
    synchronized boolean tryAdmit() {
        long now = System.nanoTime();
        tokens = Math.min(perSecond, tokens + (now - refilledNanos) / 1e9 * perSecond);
        refilledNanos = now;
        if (tokens < 1) {
            return false;
        }
        tokens -= 1;
        return true;
    }

    @Override
    public boolean beforeHandshake(ServerHttpRequest request, ServerHttpResponse response, WebSocketHandler handler,
            Map<String, Object> attributes) {
        String user = UriComponentsBuilder.fromUri(request.getURI()).build().getQueryParams().getFirst("user");
        if (user == null || !USER.matcher(user).matches()) {
            response.setStatusCode(HttpStatus.BAD_REQUEST);
            return false;
        }
        if (!tryAdmit()) {
            response.setStatusCode(HttpStatus.SERVICE_UNAVAILABLE);
            response.getHeaders().set(HttpHeaders.RETRY_AFTER,
                    Integer.toString(ThreadLocalRandom.current().nextInt(1, 6)));
            return false;
        }
        attributes.put("user", user);
        return true;
    }

    @Override
    public void afterHandshake(ServerHttpRequest request, ServerHttpResponse response, WebSocketHandler handler,
            Exception exception) {
    }
}
