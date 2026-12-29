package lab.chat;

import java.util.List;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.concurrent.atomic.AtomicInteger;
import org.springframework.ai.chat.messages.AssistantMessage;
import org.springframework.ai.chat.model.ChatModel;
import org.springframework.ai.chat.model.ChatResponse;
import org.springframework.ai.chat.model.Generation;
import org.springframework.ai.chat.prompt.Prompt;
import reactor.core.publisher.Flux;

/** Un modelo de mentira: hace lo que la prueba le dice, sin red ni tokens. */
class ScriptedModel implements ChatModel {

    volatile Flux<String> script = Flux.just("Hola", ", ", "mundo");
    final AtomicInteger cancelled = new AtomicInteger();
    final List<Prompt> prompts = new CopyOnWriteArrayList<>();

    @Override
    public Flux<ChatResponse> stream(Prompt prompt) {
        prompts.add(prompt);
        return script.map(ScriptedModel::response).doOnCancel(cancelled::incrementAndGet);
    }

    @Override
    public ChatResponse call(Prompt prompt) {
        return response("Un título de prueba");
    }

    private static ChatResponse response(String text) {
        return new ChatResponse(List.of(new Generation(new AssistantMessage(text))));
    }
}
