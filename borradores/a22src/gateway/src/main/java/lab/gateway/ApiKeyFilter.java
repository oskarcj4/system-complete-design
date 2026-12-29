package lab.gateway;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Optional;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.cloud.gateway.filter.GatewayFilterChain;
import org.springframework.cloud.gateway.filter.GlobalFilter;
import org.springframework.core.Ordered;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Component;
import org.springframework.web.server.ServerWebExchange;
import reactor.core.publisher.Mono;

/** Cambia la clave por un X-User que el cliente no puede falsificar. */
@Component
public class ApiKeyFilter implements GlobalFilter, Ordered {
  private final Map<String, byte[]> keys = new LinkedHashMap<>();

  public ApiKeyFilter(@Value("${lab.keys}") String spec) {
    for (String pair : spec.split(",")) {
      String[] p = pair.strip().split(":", 2);
      if (p.length == 2 && p[1].length() >= 16) {
        keys.put(p[0], p[1].getBytes(StandardCharsets.UTF_8));
      }
    }
    if (keys.isEmpty()) {
      throw new IllegalStateException("LAB_KEYS necesita usuario:clave con claves de 16 o más");
    }
  }

  @Override
  public Mono<Void> filter(ServerWebExchange exchange, GatewayFilterChain chain) {
    var request = exchange.getRequest();
    boolean api = request.getPath().value().startsWith("/v1/");
    Optional<String> user = api
        ? userFor(request.getHeaders().getFirst(HttpHeaders.AUTHORIZATION))
        : Optional.empty();
    if (api && user.isEmpty()) {
      exchange.getResponse().setStatusCode(HttpStatus.UNAUTHORIZED);
      return exchange.getResponse().setComplete();
    }
    var forwarded = request.mutate().headers(h -> {
      h.remove("X-User");
      h.remove(HttpHeaders.AUTHORIZATION);
      user.ifPresent(u -> h.set("X-User", u));
    }).build();
    return chain.filter(exchange.mutate().request(forwarded).build());
  }

  Optional<String> userFor(String authorization) {
    if (authorization == null || !authorization.startsWith("Bearer ")) {
      return Optional.empty();
    }
    byte[] given = authorization.substring(7).getBytes(StandardCharsets.UTF_8);
    String found = null;
    // Se comparan todas, en tiempo constante, para no decir cuál casi acierta.
    for (var e : keys.entrySet()) {
      if (MessageDigest.isEqual(e.getValue(), given)) {
        found = e.getKey();
      }
    }
    return Optional.ofNullable(found);
  }

  @Override
  public int getOrder() {
    return -100;
  }
}
