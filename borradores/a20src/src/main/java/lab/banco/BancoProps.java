package lab.banco;

import java.time.Duration;
import org.springframework.boot.context.properties.ConfigurationProperties;

/** Los tres límites de una generación, en application.yaml bajo "banco". */
@ConfigurationProperties("banco")
public record BancoProps(Duration plazo, int numCtx, int maxTokensTope) {
}
