package lab.banco.generacion;

import java.time.Duration;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicLong;
import java.util.concurrent.atomic.AtomicReference;
import lab.banco.BancoProps;
import org.springframework.ai.chat.messages.Message;
import org.springframework.ai.chat.messages.SystemMessage;
import org.springframework.ai.chat.messages.UserMessage;
import org.springframework.ai.chat.model.ChatModel;
import org.springframework.ai.chat.model.ChatResponse;
import org.springframework.ai.chat.prompt.Prompt;
import org.springframework.ai.ollama.api.OllamaChatOptions;
import org.springframework.stereotype.Service;

/** Pide una generación en streaming y la mide. */
@Service
public class Generador {

    private static final String INSTRUCCION = "Responde en español, en texto plano.";

    private final ChatModel modelo;
    private final BancoProps props;

    public Generador(ChatModel modelo, BancoProps props) {
        this.modelo = modelo;
        this.props = props;
    }

    public Medicion generar(Pedido pedido) {
        AtomicLong primerToken = new AtomicLong();
        AtomicReference<ChatResponse> ultima = new AtomicReference<>();
        StringBuffer texto = new StringBuffer();
        Prompt prompt = prompt(pedido);
        long inicio = System.nanoTime();
        try {
            modelo.stream(prompt)
                    .doOnNext(parte -> {
                        String trozo = textoDe(parte);
                        if (!trozo.isEmpty()) {
                            primerToken.compareAndSet(0, System.nanoTime());
                            texto.append(trozo);
                        }
                        ultima.set(parte);
                    })
                    .then()
                    // El plazo cubre toda la generación. Al vencer se cancela la suscripción y se cierra la conexión.
                    .timeout(props.plazo())
                    .block();
        } catch (RuntimeException e) {
            throw Clasificador.clasificar(e);
        }
        long fin = System.nanoTime();
        return medir(pedido, ultima.get(), inicio, primerToken.get(), fin, texto.toString());
    }

    private Prompt prompt(Pedido pedido) {
        String sistema = pedido.evitarCache()
                // Va al principio: el caché de prefijo solo reusa lo que coincide desde el primer token.
                ? "Sesión " + UUID.randomUUID() + ". " + INSTRUCCION
                : INSTRUCCION;
        List<Message> mensajes = List.of(new SystemMessage(sistema), new UserMessage(pedido.prompt()));
        var opciones = OllamaChatOptions.builder()
                .model(pedido.modelo())
                .numPredict(Math.min(pedido.maxTokens(), props.maxTokensTope()))
                .numCtx(props.numCtx())
                .temperature(0.0)
                .seed(7);
        if (pedido.keepAlive() != null) {
            opciones.keepAlive(pedido.keepAlive());
        }
        return new Prompt(mensajes, opciones.build());
    }

    private static String textoDe(ChatResponse parte) {
        var resultado = parte.getResult();
        if (resultado == null || resultado.getOutput().getText() == null) {
            return "";
        }
        return resultado.getOutput().getText();
    }

    private static Medicion medir(Pedido pedido, ChatResponse ultima, long inicio, long primerToken, long fin,
            String texto) {
        if (ultima == null || !Boolean.TRUE.equals(ultima.getMetadata().get("done"))) {
            throw new FalloGeneracion(FalloGeneracion.Tipo.MOTOR,
                    "El stream de Ollama terminó sin el mensaje final (done)", null);
        }
        var datos = ultima.getMetadata();
        int tokensSalida = entero(datos.get("eval-count"));
        Duration decode = duracion(datos.get("eval-duration"));
        double porSegundo = decode.isZero() ? 0 : tokensSalida / (decode.toNanos() / 1e9);
        return new Medicion(
                pedido.modelo(),
                primerToken == 0 ? 0 : (primerToken - inicio) / 1_000_000,
                (fin - inicio) / 1_000_000,
                duracion(datos.get("load-duration")).toMillis(),
                entero(datos.get("prompt-eval-count")),
                duracion(datos.get("prompt-eval-duration")).toMillis(),
                tokensSalida,
                decode.toMillis(),
                Math.round(porSegundo * 10) / 10.0,
                ultima.getResult() == null ? null : ultima.getResult().getMetadata().getFinishReason(),
                texto);
    }

    private static int entero(Object valor) {
        return valor instanceof Integer n ? n : 0;
    }

    private static Duration duracion(Object valor) {
        return valor instanceof Duration d ? d : Duration.ZERO;
    }
}
