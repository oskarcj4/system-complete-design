package lab.cuotas;

import static org.assertj.core.api.Assertions.assertThat;

import java.time.Duration;
import org.junit.jupiter.api.Test;

class RouterTest {
  private final Router router = new Router(new Props(4000, 10, 10, 256,
      Duration.ofSeconds(30), Duration.ofSeconds(15), Duration.ofMinutes(10), 80,
      "chico", "mediano", 1, 3, "", Duration.ofSeconds(180), "10m", false));

  @Test
  void unPromptCortoVaAlModeloChico() {
    // "hola": (4 + 3) / 4 + 20 = 21 tokens; (21 + 256) x 1 = 277
    assertThat(router.route("hola", 256)).isEqualTo(new Router.Route("chico", 1, 21, 277));
  }

  @Test
  void unPromptLargoVaAlMedianoYReservaMas() {
    // 400 caracteres: 100 + 20 = 120 tokens; (120 + 256) x 3 = 1128
    assertThat(router.route("a".repeat(400), 256))
        .isEqualTo(new Router.Route("mediano", 3, 120, 1128));
  }

  @Test
  void elUmbralIncluyeElBorde() {
    assertThat(router.route("a".repeat(240), 10).model()).isEqualTo("chico");
    assertThat(router.route("a".repeat(241), 10).model()).isEqualTo("mediano");
  }
}
