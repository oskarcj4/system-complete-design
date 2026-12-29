package lab.chat.context;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedList;
import java.util.List;
import java.util.Map;
import lab.chat.store.MessageRow;
import org.springframework.ai.chat.messages.AssistantMessage;
import org.springframework.ai.chat.messages.Message;
import org.springframework.ai.chat.messages.SystemMessage;
import org.springframework.ai.chat.messages.UserMessage;

/** Arma la ventana deslizante. No toca la base ni el modelo: se prueba sola. */
public final class ContextBuilder {

    static final String SYSTEM = "Eres un asistente que responde en español, con frases cortas y claras.";
    static final String CUT_MARK = " [respuesta interrumpida]";

    private ContextBuilder() {
    }

    /** Aproximación: un token cada cuatro caracteres, más cuatro por las marcas de cada mensaje. */
    public static int estimate(String text) {
        return (text.length() + 3) / 4 + 4;
    }

    /** Empareja preguntas y respuestas. Las que no dejaron texto se descartan enteras. */
    public static List<Exchange> exchanges(List<MessageRow> rows) {
        Map<Long, String> questions = new HashMap<>();
        List<Exchange> exchanges = new ArrayList<>();
        for (MessageRow row : rows) {
            if (row.role().equals("user")) {
                questions.put(row.id(), row.content());
            } else if (!row.status().equals("generating") && !row.content().isBlank()) {
                String answer = row.status().equals("cancelled") || row.status().equals("error")
                        ? row.content() + CUT_MARK
                        : row.content();
                exchanges.add(new Exchange(row.id(), questions.get(row.replyTo()), answer));
            }
        }
        return exchanges;
    }

    public static Window build(String summary, long summaryUpto, List<Exchange> exchanges,
                               String question, int budget) {
        String system = summary.isBlank()
                ? SYSTEM
                : SYSTEM + "\nResumen de lo que se habló antes:\n" + summary;
        int used = estimate(system) + estimate(question);

        // Del par más nuevo al más viejo, hasta que uno no entra.
        LinkedList<Exchange> kept = new LinkedList<>();
        List<Exchange> pending = exchanges.stream().filter(e -> e.assistantId() > summaryUpto).toList();
        int oldest = pending.size();
        while (oldest > 0) {
            Exchange e = pending.get(oldest - 1);
            int cost = estimate(e.question()) + estimate(e.answer());
            if (used + cost > budget) {
                break;
            }
            used += cost;
            kept.addFirst(e);
            oldest--;
        }

        List<Message> messages = new ArrayList<>();
        messages.add(new SystemMessage(system));
        for (Exchange e : kept) {
            messages.add(new UserMessage(e.question()));
            messages.add(new AssistantMessage(e.answer()));
        }
        messages.add(new UserMessage(question));
        return new Window(messages, List.copyOf(pending.subList(0, oldest)), used);
    }
}
