package lab.banco;

import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.io.OutputStream;
import java.io.UncheckedIOException;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.concurrent.Executors;

/** Un servidor HTTP del JDK que contesta como Ollama. Sin modelo, sin Docker y sin red. */
final class OllamaFalso {

    /** Qué hacer con cada POST /api/chat. */
    interface Guion {
        void atender(HttpExchange intercambio) throws Exception;
    }

    final List<String> pedidos = new CopyOnWriteArrayList<>();
    volatile Guion guion = OllamaFalso::responderBien;
    private final HttpServer servidor;

    OllamaFalso() {
        try {
            servidor = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
        servidor.setExecutor(Executors.newVirtualThreadPerTaskExecutor());
        servidor.createContext("/api/chat", intercambio -> {
            pedidos.add(new String(intercambio.getRequestBody().readAllBytes(), StandardCharsets.UTF_8));
            try {
                guion.atender(intercambio);
            } catch (Exception e) {
                // El cliente colgó o la prueba terminó: no hay nada que contestar.
            } finally {
                intercambio.close();
            }
        });
        servidor.start();
    }

    String url() {
        return "http://127.0.0.1:" + servidor.getAddress().getPort();
    }

    void reiniciar() {
        pedidos.clear();
        guion = OllamaFalso::responderBien;
    }

    /** Dos trozos de texto y el mensaje final, con las duraciones en nanosegundos como las manda Ollama. */
    static void responderBien(HttpExchange intercambio) throws IOException {
        intercambio.getResponseHeaders().add("Content-Type", "application/x-ndjson");
        intercambio.sendResponseHeaders(200, 0);
        OutputStream salida = intercambio.getResponseBody();
        linea(salida, trozo("Una cola "));
        linea(salida, trozo("guarda mensajes."));
        linea(salida, """
                {"model":"m","created_at":"2026-01-01T00:00:00Z","message":{"role":"assistant","content":""},\
                "done":true,"done_reason":"stop","total_duration":2500000000,"load_duration":300000000,\
                "prompt_eval_count":20,"prompt_eval_duration":200000000,"eval_count":40,"eval_duration":2000000000}""");
    }

    static String trozo(String texto) {
        return "{\"model\":\"m\",\"created_at\":\"2026-01-01T00:00:00Z\","
                + "\"message\":{\"role\":\"assistant\",\"content\":\"" + texto + "\"},\"done\":false}";
    }

    static void linea(OutputStream salida, String json) throws IOException {
        salida.write((json + "\n").getBytes(StandardCharsets.UTF_8));
        salida.flush();
    }

    static Guion error(int estado, String mensaje) {
        return intercambio -> {
            byte[] cuerpo = ("{\"error\":\"" + mensaje + "\"}").getBytes(StandardCharsets.UTF_8);
            intercambio.getResponseHeaders().add("Content-Type", "application/json");
            intercambio.sendResponseHeaders(estado, cuerpo.length);
            intercambio.getResponseBody().write(cuerpo);
        };
    }
}
