package lab.chat.context;

import java.util.List;
import org.springframework.ai.chat.messages.Message;

/**
 * @param messages  lo que se le manda al modelo
 * @param dropped   pares que no entraron y todavía no están en el resumen
 * @param estimated tokens estimados del prompt
 */
public record Window(List<Message> messages, List<Exchange> dropped, int estimated) {
}
