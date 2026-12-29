package lab.chat.gen;

import java.io.IOException;
import java.time.Duration;
import java.util.Map;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.ScheduledFuture;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicBoolean;
import lab.chat.store.ConversationStore;
import org.springframework.ai.chat.model.ChatResponse;
import org.springframework.http.MediaType;
import org.springframework.web.servlet.mvc.method.annotation.SseEmitter;
import reactor.core.Disposable;
import reactor.core.Disposables;
import reactor.core.publisher.Flux;
import reactor.core.scheduler.Schedulers;

/** Una respuesta en curso: lee del modelo, escribe al cliente y la cierra una sola vez. */
class Generation {

    private final Turn turn;
    private final SseEmitter emitter;
    private final ConversationStore store;
    private final Duration heartbeat;
    private final Duration idleTimeout;
    private final Runnable afterAnswer;

    private final StringBuilder text = new StringBuilder();
    private final AtomicBoolean finished = new AtomicBoolean();
    private final Disposable.Swap upstream = Disposables.swap();
    private ScheduledFuture<?> beats;
    private String finishReason;
    private Integer promptTokens;
    private Integer completionTokens;

    Generation(Turn turn, SseEmitter emitter, ConversationStore store,
               Duration heartbeat, Duration idleTimeout, Runnable afterAnswer) {
        this.turn = turn;
        this.emitter = emitter;
        this.store = store;
        this.heartbeat = heartbeat;
        this.idleTimeout = idleTimeout;
        this.afterAnswer = afterAnswer;
    }

    synchronized void start(Flux<ChatResponse> answer, ScheduledExecutorService scheduler) {
        emitter.onError(e -> finish("cancelled"));
        emitter.onTimeout(() -> finish("cancelled"));
        send("start", Map.of("userMessageId", turn.userId(), "assistantMessageId", turn.assistantId()));
        long every = heartbeat.toMillis();
        beats = scheduler.scheduleAtFixedRate(this::beat, every, every, TimeUnit.MILLISECONDS);
        upstream.update(answer
                .timeout(idleTimeout)
                // El stream llega en un hilo de Netty; escribir y guardar bloquean, así que se cambia de hilo.
                .publishOn(Schedulers.boundedElastic())
                .subscribe(this::onChunk, e -> finish("error"), this::onComplete));
    }

    private synchronized void onChunk(ChatResponse chunk) {
        if (finished.get()) {
            return;
        }
        var usage = chunk.getMetadata().getUsage();
        if (usage != null && usage.getCompletionTokens() != null && usage.getCompletionTokens() > 0) {
            promptTokens = usage.getPromptTokens();
            completionTokens = usage.getCompletionTokens();
        }
        var result = chunk.getResult();
        if (result == null) {
            return;
        }
        String reason = result.getMetadata().getFinishReason();
        if (reason != null && !reason.isBlank()) {
            finishReason = reason;
        }
        String token = result.getOutput().getText();
        if (token != null && !token.isEmpty()) {
            text.append(token);
            send("token", Map.of("t", token));
        }
    }

    private synchronized void onComplete() {
        finish("length".equalsIgnoreCase(finishReason) ? "truncated" : "complete");
    }

    /** Cada pocos segundos: un comentario SSE para notar que el cliente se fue, y un guardado parcial. */
    private synchronized void beat() {
        if (finished.get()) {
            return;
        }
        try {
            emitter.send(SseEmitter.event().comment("latido"));
        } catch (IOException | IllegalStateException e) {
            finish("cancelled");
            return;
        }
        store.flush(turn.assistantId(), text.toString());
    }

    private synchronized void send(String name, Object data) {
        try {
            emitter.send(SseEmitter.event().name(name).data(data, MediaType.APPLICATION_JSON));
        } catch (IOException | IllegalStateException e) {
            finish("cancelled");
        }
    }

    private synchronized void finish(String status) {
        if (!finished.compareAndSet(false, true)) {
            return;
        }
        upstream.dispose();             // cierra la conexión con Ollama
        if (beats != null) {
            beats.cancel(false);
        }
        store.finish(turn.assistantId(), status, text.toString(), promptTokens, completionTokens);
        if (!status.equals("cancelled")) {
            if (status.equals("error")) {
                send("error", Map.of("code", "model_unavailable"));
            } else {
                send("done", Map.of(
                        "status", status,
                        "promptTokens", promptTokens == null ? 0 : promptTokens,
                        "completionTokens", completionTokens == null ? 0 : completionTokens));
                afterAnswer.run();
            }
            emitter.complete();
        }
    }
}
