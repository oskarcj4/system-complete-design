package lab.chat.gen;

import java.io.IOException;
import java.time.Duration;
import java.util.Map;
import java.util.concurrent.BlockingQueue;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.TimeUnit;
import lab.chat.store.ConversationStore;
import org.springframework.ai.chat.model.ChatResponse;
import org.springframework.http.MediaType;
import org.springframework.web.servlet.mvc.method.annotation.SseEmitter;
import reactor.core.Disposable;
import reactor.core.scheduler.Schedulers;

/**
 * La misma respuesta en curso, con un solo escritor: un hilo virtual es el único que toca el texto, el emitter
 * y la fila. Los demás le mandan eventos por una cola acotada, así que no hace falta ningún lock.
 */
class Generation {

    static final int QUEUE_SIZE = 64;

    private sealed interface Event {
    }

    private record Chunk(ChatResponse response) implements Event {
    }

    private record End(String status) implements Event {
    }

    private final Turn turn;
    private final SseEmitter emitter;
    private final ConversationStore store;
    private final Duration heartbeat;
    private final Duration idleTimeout;
    private final Runnable afterAnswer;

    private final BlockingQueue<Event> queue = new LinkedBlockingQueue<>(QUEUE_SIZE);
    private volatile boolean closed;
    private volatile boolean clientGone;

    // Solo los lee y escribe el hilo escritor.
    private final StringBuilder text = new StringBuilder();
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

    /** El scheduler ya no hace falta: el latido sale del tiempo de espera de la cola. */
    void start(reactor.core.publisher.Flux<ChatResponse> answer, ScheduledExecutorService unused) {
        emitter.onError(e -> clientGone = true);
        emitter.onTimeout(() -> clientGone = true);
        Disposable upstream = answer
                .timeout(idleTimeout)
                .publishOn(Schedulers.boundedElastic())
                .subscribe(chunk -> offer(new Chunk(chunk)),
                        e -> offer(new End("error")),
                        () -> offer(new End("complete")));
        Thread.ofVirtual().name("stream-" + turn.assistantId()).start(() -> write(upstream));
    }

    /** Si el cliente lee lento, la cola se llena y el productor espera aquí: la presión llega hasta Ollama. */
    private void offer(Event event) {
        try {
            while (!closed && !queue.offer(event, 200, TimeUnit.MILLISECONDS)) {
                // la cola sigue llena: se reintenta mientras el escritor siga vivo
            }
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
    }

    private void write(Disposable upstream) {
        String status = "error";
        try {
            status = consume();
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        } finally {
            closed = true;
            upstream.dispose();
            close(status);
        }
    }

    private String consume() throws InterruptedException {
        if (!send("start", Map.of("userMessageId", turn.userId(), "assistantMessageId", turn.assistantId()))) {
            return "cancelled";
        }
        long nextBeat = System.nanoTime() + heartbeat.toNanos();
        while (true) {
            Event event = queue.poll(Math.max(0, nextBeat - System.nanoTime()), TimeUnit.NANOSECONDS);
            if (clientGone) {
                return "cancelled";
            }
            if (System.nanoTime() >= nextBeat) {
                if (!beat()) {
                    return "cancelled";
                }
                nextBeat = System.nanoTime() + heartbeat.toNanos();
            }
            switch (event) {
                case null -> {
                }
                case Chunk(ChatResponse response) -> {
                    if (!onChunk(response)) {
                        return "cancelled";
                    }
                }
                case End(String status) -> {
                    boolean cut = status.equals("complete") && "length".equalsIgnoreCase(finishReason);
                    return cut ? "truncated" : status;
                }
            }
        }
    }

    private boolean onChunk(ChatResponse chunk) {
        var usage = chunk.getMetadata().getUsage();
        if (usage != null && usage.getCompletionTokens() != null && usage.getCompletionTokens() > 0) {
            promptTokens = usage.getPromptTokens();
            completionTokens = usage.getCompletionTokens();
        }
        var result = chunk.getResult();
        if (result == null) {
            return true;
        }
        String reason = result.getMetadata().getFinishReason();
        if (reason != null && !reason.isBlank()) {
            finishReason = reason;
        }
        String token = result.getOutput().getText();
        if (token == null || token.isEmpty()) {
            return true;
        }
        text.append(token);
        return send("token", Map.of("t", token));
    }

    private boolean beat() {
        try {
            emitter.send(SseEmitter.event().comment("latido"));
        } catch (IOException | IllegalStateException e) {
            return false;
        }
        store.flush(turn.assistantId(), text.toString());
        return true;
    }

    private boolean send(String name, Object data) {
        try {
            emitter.send(SseEmitter.event().name(name).data(data, MediaType.APPLICATION_JSON));
            return true;
        } catch (IOException | IllegalStateException e) {
            return false;
        }
    }

    private void close(String status) {
        store.finish(turn.assistantId(), status, text.toString(), promptTokens, completionTokens);
        if (status.equals("cancelled")) {
            return;
        }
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
