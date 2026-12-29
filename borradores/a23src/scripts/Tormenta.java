// Abre N conexiones y, cuando se caen, las vuelve a abrir. Cada segundo imprime cuántas están abiertas,
// cuántos intentos hubo y cuántos se rechazaron.
//   java scripts/Tormenta.java 900               con jitter completo
//   java scripts/Tormenta.java 900 --sin-jitter  todas reintentan en los mismos instantes
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.WebSocket;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.CompletionStage;
import java.util.concurrent.ThreadLocalRandom;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicInteger;

public class Tormenta {

    static final HttpClient HTTP = HttpClient.newHttpClient();
    static final AtomicInteger open = new AtomicInteger();
    static final AtomicInteger attempts = new AtomicInteger();
    static final AtomicInteger rejected = new AtomicInteger();
    static String url = "ws://localhost:8080/ws";
    static boolean jitter = true;

    public static void main(String[] args) throws Exception {
        int clients = Integer.parseInt(args[0]);
        for (int i = 1; i < args.length; i++) {
            if (args[i].equals("--sin-jitter")) jitter = false;
            if (args[i].equals("--url")) url = args[++i];
        }
        for (int i = 0; i < clients; i++) {
            later(i * 20L, "t" + i);                   // entrada escalonada: 50 por segundo
        }
        for (int second = 1; ; second++) {
            Thread.sleep(1000);
            System.out.printf("s=%-3d abiertas=%-4d intentos=%-4d rechazos=%d%n",
                    second, open.get(), attempts.getAndSet(0), rejected.getAndSet(0));
        }
    }

    static void later(long millis, String user) {
        CompletableFuture.delayedExecutor(millis, TimeUnit.MILLISECONDS).execute(() -> connect(user, 0));
    }

    static void connect(String user, int attempt) {
        attempts.incrementAndGet();
        HTTP.newWebSocketBuilder().buildAsync(URI.create(url + "?user=" + user), new WebSocket.Listener() {
            boolean counted;

            @Override
            public void onOpen(WebSocket ws) {
                counted = true;
                open.incrementAndGet();
                ws.request(Long.MAX_VALUE);
            }

            @Override
            public CompletionStage<?> onText(WebSocket ws, CharSequence data, boolean last) {
                // El aviso de apagado: con jitter, se va cuando el servidor le dijo; sin jitter, de inmediato.
                String text = data.toString();
                if (text.contains("\"reconnect\"")) {
                    long afterMs = Long.parseLong(text.replaceAll(".*\"afterMs\":(\\d+).*", "$1"));
                    CompletableFuture.delayedExecutor(jitter ? afterMs : 0, TimeUnit.MILLISECONDS)
                            .execute(() -> ws.sendClose(WebSocket.NORMAL_CLOSURE, "drain"));
                }
                return null;
            }

            @Override
            public CompletionStage<?> onClose(WebSocket ws, int status, String reason) {
                lost();
                return null;
            }

            @Override
            public void onError(WebSocket ws, Throwable error) {
                lost();
            }

            private void lost() {
                if (counted) {
                    counted = false;
                    open.decrementAndGet();
                    retry(user, 0);
                }
            }
        }).whenComplete((ws, error) -> {
            if (error != null) {
                rejected.incrementAndGet();
                retry(user, attempt + 1);
            }
        });
    }

    /** El tope se duplica: 1 s, 2 s, 4 s... hasta 30 s. Con jitter, la espera es al azar entre 0 y el tope. */
    static void retry(String user, int attempt) {
        long cap = Math.min(30_000, 1000L << Math.min(attempt, 10));
        long wait = jitter ? ThreadLocalRandom.current().nextLong(cap) : cap;
        CompletableFuture.delayedExecutor(wait, TimeUnit.MILLISECONDS).execute(() -> connect(user, attempt));
    }
}
