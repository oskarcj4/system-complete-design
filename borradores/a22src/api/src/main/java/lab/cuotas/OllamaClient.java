package lab.cuotas;

import java.net.http.HttpClient;
import java.time.Duration;
import java.util.List;
import java.util.Map;
import org.springframework.boot.autoconfigure.condition.ConditionalOnMissingBean;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.client.JdkClientHttpRequestFactory;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;

@Configuration
public class OllamaClient {

  @Bean
  @ConditionalOnMissingBean
  ModelClient modelClient(Props props) {
    var http = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(3)).build();
    var factory = new JdkClientHttpRequestFactory(http);
    factory.setReadTimeout(props.ollamaTimeout());
    var rest = RestClient.builder().baseUrl(props.ollamaUrl()).requestFactory(factory).build();

    return (model, prompt, maxTokens) -> {
      var body = Map.of(
          "model", model,
          "messages", List.of(Map.of("role", "user", "content", prompt)),
          "stream", false,
          "think", false,
          "keep_alive", props.keepAlive(),
          "options", Map.of("num_predict", maxTokens, "num_ctx", 2048));
      try {
        Chat r = rest.post().uri("/api/chat").body(body).retrieve().body(Chat.class);
        return new ModelClient.Reply(r.message().content(),
            r.prompt_eval_count(), r.eval_count());
      } catch (RestClientException e) {
        throw new ModelClient.ModelException("Ollama no respondió", e);
      }
    };
  }

  record Chat(Message message, int prompt_eval_count, int eval_count, String done_reason) {
  }

  record Message(String role, String content) {
  }
}
