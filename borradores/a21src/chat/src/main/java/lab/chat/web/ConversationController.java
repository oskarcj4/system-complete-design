package lab.chat.web;

import jakarta.validation.Valid;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import lab.chat.gen.GenerationService;
import lab.chat.gen.Turn;
import lab.chat.store.BeginResult;
import lab.chat.store.ConversationRow;
import lab.chat.store.ConversationStore;
import lab.chat.store.MessageRow;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.servlet.mvc.method.annotation.SseEmitter;

@RestController
@RequestMapping("/api/conversations")
public class ConversationController {

    record Detail(UUID id, String title, String summary, List<MessageRow> messages) {
    }

    private final ConversationStore store;
    private final GenerationService generations;

    public ConversationController(ConversationStore store, GenerationService generations) {
        this.store = store;
        this.generations = generations;
    }

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    Map<String, UUID> create() {
        return Map.of("id", store.create());
    }

    @GetMapping
    List<ConversationRow> list() {
        return store.list();
    }

    @GetMapping("/{id}")
    Detail detail(@PathVariable UUID id) {
        ConversationRow c = require(id);
        return new Detail(c.id(), c.title(), c.summary(), store.messages(id));
    }

    @PostMapping("/{id}/messages")
    ResponseEntity<SseEmitter> send(@PathVariable UUID id,
                                    @RequestHeader("Idempotency-Key") UUID key,
                                    @Valid @RequestBody SendRequest request) {
        ConversationRow conversation = require(id);
        SseEmitter emitter = switch (store.begin(id, key, request.content())) {
            case BeginResult.Started(long userId, long assistantId) ->
                    generations.generate(conversation, new Turn(id, userId, assistantId), request.content());
            case BeginResult.Duplicate(MessageRow user, MessageRow assistant) -> {
                if (!user.content().equals(request.content())) {
                    throw new ApiException(HttpStatus.UNPROCESSABLE_CONTENT, "key_reused",
                            "Esa Idempotency-Key se usó con otro texto.", null);
                }
                if (assistant.status().equals("generating")) {
                    throw new ApiException(HttpStatus.CONFLICT, "in_progress",
                            "Ese mensaje se está respondiendo.", 2);
                }
                yield generations.replay(id, user, assistant);
            }
            case BeginResult.Busy() -> throw new ApiException(HttpStatus.CONFLICT, "generation_in_progress",
                    "La conversación ya tiene una respuesta en curso.", 2);
        };
        return ResponseEntity.ok()
                .contentType(MediaType.TEXT_EVENT_STREAM)
                .header("Cache-Control", "no-cache")
                .body(emitter);
    }

    private ConversationRow require(UUID id) {
        return store.find(id).orElseThrow(() ->
                new ApiException(HttpStatus.NOT_FOUND, "not_found", "No existe esa conversación.", null));
    }
}
