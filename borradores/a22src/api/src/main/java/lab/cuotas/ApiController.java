package lab.cuotas;

import jakarta.validation.Valid;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;
import java.util.Map;
import org.springframework.dao.DataAccessException;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.ProblemDetail;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/** X-User lo pone el gateway después de validar la clave. La api no se publica fuera del compose. */
@RestController
@RequestMapping("/v1")
public class ApiController {
  private final QuotaStore store;
  private final Router router;
  private final Metrics metrics;
  private final Props props;

  public ApiController(QuotaStore store, Router router, Metrics metrics, Props props) {
    this.store = store;
    this.router = router;
    this.metrics = metrics;
    this.props = props;
  }

  @PostMapping("/jobs")
  public ResponseEntity<Object> create(@RequestHeader("X-User") String user,
      @Valid @RequestBody JobRequest body) {
    int maxTokens = body.maxTokens() == null ? props.maxTokens()
        : Math.min(body.maxTokens(), props.maxTokens());
    var admission = store.admit(user, body.prompt(), maxTokens,
        router.route(body.prompt(), maxTokens));

    return switch (admission) {
      case QuotaStore.Admission.Accepted a -> {
        metrics.admission("accepted");
        yield ResponseEntity.accepted()
            .header(HttpHeaders.LOCATION, "/v1/jobs/" + a.id())
            .body(a);
      }
      case QuotaStore.Admission.Rejected r -> {
        metrics.admission(r.reason().name().toLowerCase());
        yield reject(r);
      }
    };
  }

  private ResponseEntity<Object> reject(QuotaStore.Admission.Rejected r) {
    if (r.reason() == QuotaStore.Reason.TOO_BIG) {
      return problem(HttpStatus.CONTENT_TOO_LARGE, "too_large",
          "La petición cuesta " + r.detail() + " unidades y el máximo es " + props.capacity(), null);
    }
    String detail = switch (r.reason()) {
      case NO_QUOTA -> "No te alcanza la cuota";
      case BUSY -> "Ya tienes una petición en curso";
      case QUEUE_FULL -> "La cola está llena";
      default -> "Rechazada";
    };
    return problem(HttpStatus.TOO_MANY_REQUESTS, r.reason().name().toLowerCase(), detail,
        r.detail());
  }

  @GetMapping("/jobs/{id}")
  public ResponseEntity<Object> get(@RequestHeader("X-User") String user, @PathVariable String id) {
    var view = store.view(id, user);
    if (view.isEmpty()) {
      return problem(HttpStatus.NOT_FOUND, "not_found", "No existe ese trabajo", null);
    }
    return ResponseEntity.ok(view.get());
  }

  @DeleteMapping("/jobs/{id}")
  public ResponseEntity<Object> cancel(@RequestHeader("X-User") String user,
      @PathVariable String id) {
    return switch (store.cancel(id, user)) {
      case OK -> ResponseEntity.noContent().build();
      case NOT_FOUND -> problem(HttpStatus.NOT_FOUND, "not_found", "No existe ese trabajo", null);
      case NOT_QUEUED -> problem(HttpStatus.CONFLICT, "not_queued",
          "Solo se cancela lo que todavía espera", null);
    };
  }

  @GetMapping("/me")
  public Map<String, Object> me(@RequestHeader("X-User") String user) {
    return Map.of("user", user, "remaining", store.balance(user), "capacity", props.capacity(),
        "refillPerSecond", props.refillPerSecond());
  }

  /** Sin Redis no se sabe cuánto le queda a nadie: se rechaza (fail closed). */
  @ExceptionHandler(DataAccessException.class)
  public ResponseEntity<Object> noRedis() {
    metrics.admission("unavailable");
    return problem(HttpStatus.SERVICE_UNAVAILABLE, "unavailable",
        "No puedo comprobar la cuota ahora", 5L);
  }

  private static ResponseEntity<Object> problem(HttpStatus status, String code, String detail,
      Long retryAfter) {
    var p = ProblemDetail.forStatusAndDetail(status, detail);
    p.setProperty("code", code);
    var b = ResponseEntity.status(status);
    if (retryAfter != null) {
      b.header(HttpHeaders.RETRY_AFTER, Long.toString(retryAfter));
    }
    return b.body(p);
  }

  public record JobRequest(@NotBlank @Size(max = 4000) String prompt,
      @Min(1) @Max(1024) Integer maxTokens) {
  }
}
