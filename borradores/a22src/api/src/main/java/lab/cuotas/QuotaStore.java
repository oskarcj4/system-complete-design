package lab.cuotas;

import java.time.Duration;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import org.springframework.core.io.ClassPathResource;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.data.redis.core.script.DefaultRedisScript;
import org.springframework.stereotype.Component;

/** Todo lo que se guarda en Redis. Cada cambio de saldo es un script Lua: ocurre entero o no ocurre. */
@Component
public class QuotaStore {
  static final String LOCK = "lock:gen";
  static final String QUEUE = "queue";
  static final String SEQ = "queue:seq";
  static final String RESERVATIONS = "reservations";

  private final StringRedisTemplate redis;
  private final Props props;

  @SuppressWarnings("rawtypes")
  private final DefaultRedisScript<List> admit = script("admit", List.class);
  @SuppressWarnings("rawtypes")
  private final DefaultRedisScript<List> take = script("take", List.class);
  @SuppressWarnings("rawtypes")
  private final DefaultRedisScript<List> settle = script("settle", List.class);
  @SuppressWarnings("rawtypes")
  private final DefaultRedisScript<List> cancel = script("cancel", List.class);
  @SuppressWarnings("rawtypes")
  private final DefaultRedisScript<List> sweep = script("sweep", List.class);
  private final DefaultRedisScript<Long> renew = script("renew", Long.class);
  private final DefaultRedisScript<Long> balance = script("balance", Long.class);

  public QuotaStore(StringRedisTemplate redis, Props props) {
    this.redis = redis;
    this.props = props;
  }

  private static <T> DefaultRedisScript<T> script(String name, Class<T> type) {
    DefaultRedisScript<T> s = new DefaultRedisScript<>();
    s.setLocation(new ClassPathResource("lua/" + name + ".lua"));
    s.setResultType(type);
    return s;
  }

  public Admission admit(String user, String prompt, int maxTokens, Router.Route route) {
    String id = UUID.randomUUID().toString();
    List<?> r = redis.execute(admit,
        List.of("quota:" + user, "active:" + user, QUEUE, SEQ, RESERVATIONS),
        id, user, prompt, route.model(), str(maxTokens), str(route.cost()), str(route.weight()),
        str(props.capacity()), str(props.refillPerSecond()), str(props.maxQueue()),
        str(props.heartbeat().toMillis()), str(props.queueWait().toMillis()));
    String code = (String) r.get(0);
    if (code.equals("OK")) {
      return new Admission.Accepted(id, route.model(), route.cost(),
          Integer.parseInt((String) r.get(1)), Integer.parseInt((String) r.get(2)));
    }
    long detail = Long.parseLong((String) r.get(1));
    return new Admission.Rejected(Reason.valueOf(code), detail);
  }

  public Optional<Job> take(String owner) {
    List<?> r = redis.execute(take, List.of(LOCK, QUEUE, RESERVATIONS),
        owner, str(props.lease().toMillis()), str(props.capacity()));
    if (r == null || r.isEmpty()) {
      return Optional.empty();
    }
    return Optional.of(new Job((String) r.get(0), (String) r.get(1), (String) r.get(2),
        Integer.parseInt((String) r.get(3)), Integer.parseInt((String) r.get(4)),
        Integer.parseInt((String) r.get(5))));
  }

  public boolean renew(String id, String owner) {
    Long ok = redis.execute(renew, List.of(LOCK, RESERVATIONS),
        id, owner, str(props.lease().toMillis()));
    return ok != null && ok == 1;
  }

  /** Devuelve false si otro (el barrido) ya había cerrado la reserva. */
  public boolean settle(String id, String owner, String state, long actual,
      String answer, int in, int out) {
    List<?> r = redis.execute(settle, List.of(LOCK, RESERVATIONS),
        id, owner, state, str(actual), answer, str(in), str(out), str(props.capacity()));
    return "OK".equals(r.get(0));
  }

  public CancelResult cancel(String id, String user) {
    List<?> r = redis.execute(cancel, List.of(QUEUE, RESERVATIONS),
        id, user, str(props.capacity()));
    return CancelResult.valueOf((String) r.get(0));
  }

  public Swept sweep() {
    List<?> r = redis.execute(sweep, List.of(LOCK, QUEUE, RESERVATIONS), str(props.capacity()));
    return new Swept(((Number) r.get(0)).intValue(), ((Number) r.get(1)).intValue(),
        ((Number) r.get(2)).intValue());
  }

  public long balance(String user) {
    Long v = redis.execute(balance, List.of("quota:" + user),
        str(props.capacity()), str(props.refillPerSecond()));
    return v == null ? 0 : v;
  }

  public long queueSize() {
    Long n = redis.opsForZSet().zCard(QUEUE);
    return n == null ? 0 : n;
  }

  /** Preguntar por un trabajo también lo mantiene vivo en la cola. */
  public Optional<JobView> view(String id, String user) {
    Map<Object, Object> j = redis.opsForHash().entries("job:" + id);
    if (j.isEmpty() || !user.equals(j.get("user"))) {
      return Optional.empty();
    }
    String state = (String) j.get("state");
    Long rank = null;
    if (state.equals("queued")) {
      redis.opsForValue().set("hb:" + id, "1", props.heartbeat());
      rank = redis.opsForZSet().rank(QUEUE, id);
    }
    return Optional.of(new JobView(id, state, rank == null ? null : rank + 1,
        (String) j.get("model"), Integer.parseInt((String) j.get("cost")),
        number(j.get("charged")), number(j.get("in")), number(j.get("out")),
        (String) j.get("answer")));
  }

  private static Integer number(Object o) {
    return o == null ? null : Integer.valueOf((String) o);
  }

  private static String str(long n) {
    return Long.toString(n);
  }

  public enum Reason { TOO_BIG, BUSY, QUEUE_FULL, NO_QUOTA }

  public enum CancelResult { OK, NOT_FOUND, NOT_QUEUED }

  public sealed interface Admission {
    record Accepted(String id, String model, int reserved, int remaining, int position)
        implements Admission {
    }

    /** detail: segundos a esperar, o el costo pedido cuando es TOO_BIG. */
    record Rejected(Reason reason, long detail) implements Admission {
    }
  }

  public record Job(String id, String prompt, String model, int maxTokens, int cost, int weight) {
  }

  public record Swept(int died, int expired, int abandoned) {
  }

  public record JobView(String id, String state, Long position, String model, int reserved,
      Integer charged, Integer inputTokens, Integer outputTokens, String answer) {
  }
}
