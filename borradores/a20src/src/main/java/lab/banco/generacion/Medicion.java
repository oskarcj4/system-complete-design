package lab.banco.generacion;

/**
 * Lo medido en una generación. ttftMs y totalMs los cuenta la API con su reloj; los demás los informa Ollama.
 */
public record Medicion(
        String modelo,
        long ttftMs,
        long totalMs,
        long cargaMs,
        int tokensPrompt,
        long prefillMs,
        int tokensSalida,
        long decodeMs,
        double tokensPorSegundo,
        String motivoFin,
        String texto) {
}
