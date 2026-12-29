package lab.gateway;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import org.junit.jupiter.api.Test;

class ApiKeyFilterTest {
  private final ApiKeyFilter filter = new ApiKeyFilter("ana:0123456789abcdef,beto:corta");

  @Test
  void laClaveDiceQuienEres() {
    assertThat(filter.userFor("Bearer 0123456789abcdef")).contains("ana");
  }

  @Test
  void sinClaveValidaNoHayUsuario() {
    assertThat(filter.userFor(null)).isEmpty();
    assertThat(filter.userFor("0123456789abcdef")).isEmpty();
    assertThat(filter.userFor("Bearer corta")).isEmpty();
  }

  @Test
  void sinNingunaClaveDe16NoArranca() {
    assertThatThrownBy(() -> new ApiKeyFilter("ana:corta"))
        .isInstanceOf(IllegalStateException.class);
  }
}
