import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.WebSocket;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.CompletionStage;
import java.util.concurrent.TimeUnit;
import java.util.regex.Pattern;

/**
 * Una pestaña mínima, solo con el JDK. Inserta un texto al principio del documento, que es válido
 * sobre cualquier estado, y espera su ack.
 * Uso: java scripts/Teclear.java PUERTO DOC PESTANA SEQ BASE TEXTO [SEGUNDOS]
 * BASE "-" usa la revisión actual. SEGUNDOS 0 manda y se va sin esperar.
 */
public class Teclear {

    public static void main(String[] args) throws Exception {
        String port = args[0], doc = args[1], client = args[2], seq = args[3], base = args[4], text = args[5];
        int wait = args.length > 6 ? Integer.parseInt(args[6]) : 30;
        var init = new CompletableFuture<String>();
        var answer = new CompletableFuture<String>();

        WebSocket.Listener listener = new WebSocket.Listener() {
            private final StringBuilder buffer = new StringBuilder();

            @Override
            public CompletionStage<?> onText(WebSocket ws, CharSequence data, boolean last) {
                buffer.append(data);
                if (last) {
                    String message = buffer.toString();
                    buffer.setLength(0);
                    if (message.contains("\"type\":\"init\"")) {
                        init.complete(message);
                    } else if (message.contains("\"type\":\"ack\"") && message.contains("\"seq\":" + seq + "}")) {
                        answer.complete(message);
                    } else if (message.contains("\"type\":\"resync\"") || message.contains("\"type\":\"error\"")) {
                        answer.complete(message);
                    }
                }
                ws.request(1);
                return null;
            }
        };
        var uri = URI.create("ws://localhost:" + port + "/ws/docs/" + doc + "?client=" + client + "&user=" + client);
        WebSocket ws = HttpClient.newHttpClient().newWebSocketBuilder().buildAsync(uri, listener).join();

        var rev = Pattern.compile("\"rev\":(\\d+)").matcher(init.get(10, TimeUnit.SECONDS));
        if (!rev.find()) {
            throw new IllegalStateException("el init no trae rev");
        }
        String from = base.equals("-") ? rev.group(1) : base;
        String escaped = text.replace("\\", "\\\\").replace("\"", "\\\"");
        ws.sendText("{\"type\":\"op\",\"seq\":" + seq + ",\"base\":" + from + ",\"op\":[\"" + escaped + "\"]}", true)
                .join();
        System.out.println(client + " manda seq " + seq + " sobre la revisión " + from + ": " + text);
        if (wait == 0) {
            Thread.sleep(200);
        } else {
            System.out.println("  " + answer.get(wait, TimeUnit.SECONDS));
        }
        ws.abort();
    }
}
