package lab.cuotas;

import static org.assertj.core.api.Assertions.assertThat;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.context.annotation.Import;
import org.springframework.data.redis.connection.RedisServerCommands;
import org.springframework.data.redis.core.RedisCallback;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.assertj.MockMvcTester;
import org.springframework.test.web.servlet.assertj.MvcTestResult;

@SpringBootTest(properties = "lab.worker-enabled=false")
@AutoConfigureMockMvc
@Import(TestRedis.class)
class ApiTest {
  @Autowired MockMvcTester mvc;
  @Autowired StringRedisTemplate redis;

  @BeforeEach
  void vaciar() {
    redis.execute((RedisCallback<Void>) c -> {
      c.serverCommands().flushAll(RedisServerCommands.FlushOption.SYNC);
      return null;
    });
  }

  private MvcTestResult pide(String user) {
    return mvc.post().uri("/v1/jobs").header("X-User", user)
        .contentType(MediaType.APPLICATION_JSON)
        .content("{\"prompt\":\"hola\"}")
        .exchange();
  }

  @Test
  void aceptaConLocation() {
    var r = pide("ana");
    assertThat(r).hasStatus(202);
    assertThat(r.getResponse().getHeader("Location")).startsWith("/v1/jobs/");
    assertThat(r).bodyJson().extractingPath("$.position").isEqualTo(1);
  }

  @Test
  void elSegundoRecibe429ConRetryAfter() {
    pide("ana");
    var r = pide("ana");
    assertThat(r).hasStatus(429).hasHeader("Retry-After", "5");
    assertThat(r).bodyJson().extractingPath("$.code").isEqualTo("busy");
  }

  @Test
  void elTrabajoDeOtroNoExiste() {
    String location = pide("ana").getResponse().getHeader("Location");
    assertThat(mvc.get().uri(location).header("X-User", "beto")).hasStatus(404);
  }
}
