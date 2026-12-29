package lab.cdn;

import java.time.Duration;
import org.springframework.boot.context.properties.ConfigurationProperties;

@ConfigurationProperties("cdn")
public record CdnProps(String token, Duration frescura, Duration latencia, boolean bugPrivado,
                       int maxRenders, Duration plazoRender) {
}
