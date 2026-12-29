// Un teléfono de consola. Sin dependencias: java scripts/Cliente.java ana
//   beto: hola        envía          /leer beto   marca como leído      /quien beto   presencia
// Opciones: --url ws://localhost:8080/ws   --sin-ack (nunca confirma lo que recibe)
import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.WebSocket;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.CompletionStage;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ThreadLocalRandom;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

public class Cliente {

    static String url = "ws://localhost:8080/ws";
    static String user;
    static boolean ack = true;
    static volatile WebSocket socket;
    static volatile int attempt;
    /** Enviados sin primer tilde: se reenvían al reconectar, con el mismo id. */
    static final Map<String, String> unsent = new LinkedHashMap<>();
    static final Map<String, String> mine = new ConcurrentHashMap<>();
    static final Map<String, Long> lastFrom = new ConcurrentHashMap<>();
    static final java.util.Set<String> seen = ConcurrentHashMap.newKeySet();

    public static void main(String[] args) throws Exception {
        user = args[0];
        for (int i = 1; i < args.length; i++) {
            if (args[i].equals("--url")) url = args[++i];
            if (args[i].equals("--sin-ack")) ack = false;
        }
        connect();
        var in = new BufferedReader(new InputStreamReader(System.in));
        for (String line = in.readLine(); line != null; line = in.readLine()) {
            if (line.startsWith("/leer ")) {
                String from = line.substring(6).trim();
                Long seq = lastFrom.get(from);
                if (seq != null) write("{\"type\":\"read\",\"from\":\"" + from + "\",\"seq\":" + seq + "}");
            } else if (line.startsWith("/quien ")) {
                write("{\"type\":\"presence\",\"user\":\"" + line.substring(7).trim() + "\"}");
            } else if (line.contains(":")) {
                String to = line.substring(0, line.indexOf(':')).trim();
                String text = line.substring(line.indexOf(':') + 1).trim()
                        .replace("\\", "\\\\").replace("\"", "\\\"");
                String id = UUID.randomUUID().toString();
                String frame = "{\"type\":\"send\",\"id\":\"" + id + "\",\"to\":\"" + to
                        + "\",\"text\":\"" + text + "\"}";
                synchronized (unsent) { unsent.put(id, frame); }
                mine.put(id, "pendiente");
                write(frame);
            }
        }
    }

    /** sendText no admite dos envíos a la vez: este método los pone en fila. */
    static synchronized void write(String frame) {
        WebSocket ws = socket;
        if (ws == null) return;                       // sin conexión: se reenvía al volver
        try {
            ws.sendText(frame, true).join();
        } catch (RuntimeException e) {
            System.out.println("· no se pudo escribir: " + e.getMessage());
        }
    }

    static void connect() {
        HttpClient.newHttpClient().newWebSocketBuilder()
                .buildAsync(URI.create(url + "?user=" + user), new Listener())
                .whenComplete((ws, error) -> {
                    if (error != null) {
                        System.out.println("· no entra: " + error.getCause());
                        retry(backoffMillis());
                    }
                });
    }

    /** Backoff exponencial con jitter completo: al azar entre 0 y un tope que se duplica hasta 30 s. */
    static long backoffMillis() {
        long cap = Math.min(30_000, 500L << Math.min(attempt++, 10));
        return ThreadLocalRandom.current().nextLong(cap);
    }

    static void retry(long millis) {
        System.out.println("· reconecto en " + millis + " ms");
        CompletableFuture.delayedExecutor(millis, java.util.concurrent.TimeUnit.MILLISECONDS).execute(Cliente::connect);
    }

    static final class Listener implements WebSocket.Listener {
        private final StringBuilder partial = new StringBuilder();
        private long planned = -1;

        @Override
        public void onOpen(WebSocket ws) {
            socket = ws;
            attempt = 0;
            ws.request(1);
        }

        @Override
        public CompletionStage<?> onText(WebSocket ws, CharSequence data, boolean last) {
            partial.append(data);
            if (last) {
                handle(partial.toString());
                partial.setLength(0);
            }
            ws.request(1);
            return null;
        }

        @Override
        public CompletionStage<?> onClose(WebSocket ws, int status, String reason) {
            socket = null;
            retry(planned >= 0 ? planned : backoffMillis());
            return null;
        }

        @Override
        public void onError(WebSocket ws, Throwable error) {
            socket = null;
            retry(backoffMillis());
        }

        private void handle(String json) {
            String type = field(json, "type");
            switch (type) {
                case "welcome" -> {
                    System.out.println("· conectado a " + field(json, "pod"));
                    CompletableFuture.runAsync(Cliente::resume);
                }
                case "sent" -> {
                    String id = field(json, "id");
                    synchronized (unsent) { unsent.remove(id); }
                    mine.putIfAbsent(id, "enviado");
                    mine.computeIfPresent(id, (k, v) -> v.equals("pendiente") ? "enviado" : v);
                    System.out.println("✓ enviado " + id.substring(0, 8));
                }
                case "message" -> {
                    String id = field(json, "id");
                    String from = field(json, "from");
                    long seq = Long.parseLong(field(json, "seq"));
                    lastFrom.put(from, seq);
                    System.out.println(seen.add(from + id)
                            ? "[" + seq + "] " + from + ": " + field(json, "text")
                            : "· duplicado descartado, seq " + seq);
                    if (ack) {
                        CompletableFuture.runAsync(() -> write("{\"type\":\"delivered\",\"seq\":" + seq + "}"));
                    }
                }
                case "receipt" -> {
                    String state = field(json, "state");
                    Matcher ids = Pattern.compile("[0-9a-f]{8}-[0-9a-f-]{27}").matcher(json);
                    while (ids.find()) {
                        mine.put(ids.group(), state);
                        System.out.println((state.equals("read") ? "✓✓ leído " : "✓✓ entregado ")
                                + ids.group().substring(0, 8));
                    }
                }
                case "reconnect" -> {
                    // Sigue conectado hasta que le toca: así cada cliente se va en un momento distinto.
                    long afterMs = Long.parseLong(field(json, "afterMs"));
                    System.out.println("· el pod se apaga; me cambio en " + afterMs + " ms");
                    planned = 0;
                    CompletableFuture.delayedExecutor(afterMs, java.util.concurrent.TimeUnit.MILLISECONDS)
                            .execute(() -> socket.sendClose(WebSocket.NORMAL_CLOSURE, "drain"));
                }
                default -> System.out.println(json);
            }
        }
    }

    /** Al volver: reenviar lo que no tiene primer tilde y preguntar por los recibos que faltan. */
    static void resume() {
        synchronized (unsent) { unsent.values().forEach(Cliente::write); }
        var ids = mine.entrySet().stream().filter(e -> !e.getValue().equals("read"))
                .map(e -> "\"" + e.getKey() + "\"").toList();
        if (!ids.isEmpty()) write("{\"type\":\"status\",\"ids\":[" + String.join(",", ids) + "]}");
    }

    static String field(String json, String name) {
        Matcher m = Pattern.compile("\"" + name + "\":(?:\"((?:[^\"\\\\]|\\\\.)*)\"|([0-9]+))").matcher(json);
        if (!m.find()) return "";
        return m.group(1) != null ? m.group(1).replace("\\\"", "\"").replace("\\\\", "\\") : m.group(2);
    }
}
