package lab.chat.gen;

import java.util.stream.Collectors;
import lab.chat.ChatProps;
import lab.chat.context.ContextBuilder;
import lab.chat.context.Exchange;
import lab.chat.context.Window;
import lab.chat.store.ConversationRow;
import lab.chat.store.ConversationStore;
import org.springframework.ai.chat.model.ChatModel;
import org.springframework.ai.chat.prompt.Prompt;
import org.springframework.stereotype.Component;

/** Las dos llamadas al modelo que no le muestran nada a nadie mientras ocurren. */
@Component
public class Housekeeping {

    static final int TITLE_MAX = 60;
    static final int SUMMARY_MAX = 1200;

    private final ConversationStore store;
    private final ChatModel model;
    private final ChatProps props;

    public Housekeeping(ConversationStore store, ChatModel model, ChatProps props) {
        this.store = store;
        this.model = model;
        this.props = props;
    }

    public void title(java.util.UUID id) {
        ConversationRow conversation = store.find(id).orElseThrow();
        if (conversation.title() != null) {
            return;
        }
        var exchanges = ContextBuilder.exchanges(store.messages(id));
        if (exchanges.isEmpty()) {
            return;
        }
        String raw = ask("Escribe un título de cinco palabras como máximo para una conversación que empieza así. "
                + "Responde solo con el título.\n\n" + exchanges.getFirst().question());
        String title = clean(raw);
        if (!title.isEmpty()) {
            store.setTitle(id, title);
        }
    }

    public void summarize(java.util.UUID id) {
        ConversationRow conversation = store.find(id).orElseThrow();
        Window window = ContextBuilder.build(conversation.summary(), conversation.summaryUpto(),
                ContextBuilder.exchanges(store.messages(id)), "", props.inputBudget());
        if (window.dropped().isEmpty()) {
            return;
        }
        String turns = window.dropped().stream()
                .map(e -> "Persona: " + e.question() + "\nAsistente: " + e.answer())
                .collect(Collectors.joining("\n"));
        String summary = ask("Actualiza el resumen de una conversación en menos de 150 palabras. "
                + "Conserva nombres, números y decisiones. Responde solo con el resumen.\n\n"
                + "Resumen anterior:\n" + conversation.summary() + "\n\nTurnos nuevos:\n" + turns).strip();
        if (summary.isEmpty()) {
            return;
        }
        long upto = window.dropped().stream().mapToLong(Exchange::assistantId).max().orElseThrow();
        store.saveSummary(id, summary.substring(0, Math.min(SUMMARY_MAX, summary.length())),
                conversation.summaryUpto(), upto);
    }

    /** Primera línea, sin comillas y con tope de largo: el modelo no siempre obedece. */
    static String clean(String raw) {
        String line = raw.strip().lines().findFirst().orElse("").replaceAll("[\"«»*#]", "").strip();
        return line.substring(0, Math.min(TITLE_MAX, line.length()));
    }

    private String ask(String prompt) {
        var result = model.call(new Prompt(prompt)).getResult();
        String text = result == null ? null : result.getOutput().getText();
        return text == null ? "" : text;
    }
}
