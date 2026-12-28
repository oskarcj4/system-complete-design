package lab.chat;

import java.time.Duration;
import org.springframework.boot.context.properties.ConfigurationProperties;

@ConfigurationProperties("chat")
public record ChatProps(
        int numCtx,
        int maxOutputTokens,
        int marginTokens,
        Duration heartbeat,
        Duration idleTimeout,
        Duration staleAfter) {

    /** Lo que puede ocupar el prompt: la ventana menos la respuesta y un margen para el error de estimar. */
    public int inputBudget() {
        return numCtx - maxOutputTokens - marginTokens;
    }
}
