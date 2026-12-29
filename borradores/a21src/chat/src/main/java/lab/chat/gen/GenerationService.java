package lab.chat.gen;

import jakarta.annotation.PreDestroy;
import java.io.IOException;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import lab.chat.ChatProps;
import lab.chat.context.ContextBuilder;
import lab.chat.context.Window;
import lab.chat.store.ConversationRow;
import lab.chat.store.ConversationStore;
import lab.chat.store.MessageRow;
import org.springframework.ai.chat.model.ChatModel;
import org.springframework.ai.chat.prompt.Prompt;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Service;
import org.springframework.web.servlet.mvc.method.annotation.SseEmitter;

@Service
public class GenerationService {

    private final ConversationStore store;
    private final ChatModel model;
    private final ChatProps props;
    private final BackgroundJobs jobs;
    private final ScheduledExecutorService scheduler = Executors.newScheduledThreadPool(2);

    public GenerationService(ConversationStore store, ChatModel model, ChatProps props, BackgroundJobs jobs) {
        this.store = store;
        this.model = model;
        this.props = props;
        this.jobs = jobs;
    }

    /** El turno ya está guardado; aquí se arma el prompt y se empieza a transmitir. */
    public SseEmitter generate(ConversationRow conversation, Turn turn, String question) {
        var rows = store.messages(conversation.id());
        Window window = ContextBuilder.build(conversation.summary(), conversation.summaryUpto(),
                ContextBuilder.exchanges(rows), question, props.inputBudget());
        SseEmitter emitter = new SseEmitter(300_000L);
        new Generation(turn, emitter, store, props.heartbeat(), props.idleTimeout(),
                () -> jobs.afterAnswer(turn.conversation()))
                .start(model.stream(new Prompt(window.messages())), scheduler);
        return emitter;
    }

    /** Un envío repetido: se devuelve lo que ya se guardó, sin volver a generar. */
    public SseEmitter replay(UUID conversation, MessageRow user, MessageRow assistant) {
        SseEmitter emitter = new SseEmitter();
        try {
            send(emitter, "start", Map.of("userMessageId", user.id(), "assistantMessageId", assistant.id()));
            send(emitter, "token", Map.of("t", assistant.content()));
            send(emitter, "done", Map.of("status", assistant.status(), "replayed", true));
            emitter.complete();
        } catch (IOException e) {
            emitter.completeWithError(e);
        }
        return emitter;
    }

    private static void send(SseEmitter emitter, String name, Object data) throws IOException {
        emitter.send(SseEmitter.event().name(name).data(data, MediaType.APPLICATION_JSON));
    }

    @PreDestroy
    void stop() {
        scheduler.shutdownNow();
    }
}
