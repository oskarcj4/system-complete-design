package lab.banco.generacion;

import java.util.Locale;
import java.util.concurrent.TimeoutException;
import org.springframework.web.reactive.function.client.WebClientRequestException;
import org.springframework.web.reactive.function.client.WebClientResponseException;
import reactor.core.Exceptions;

/** Traduce lo que lanza el cliente de Ollama a un FalloGeneracion. */
final class Clasificador {

    private Clasificador() {
    }

    static FalloGeneracion clasificar(RuntimeException e) {
        Throwable causa = Exceptions.unwrap(e);
        if (causa instanceof FalloGeneracion fallo) {
            return fallo;
        }
        if (causa instanceof TimeoutException) {
            return new FalloGeneracion(FalloGeneracion.Tipo.PLAZO, "La generación no terminó dentro del plazo", e);
        }
        if (causa instanceof WebClientRequestException) {
            return new FalloGeneracion(FalloGeneracion.Tipo.MOTOR_CAIDO, "No se pudo conectar con Ollama", e);
        }
        if (causa instanceof WebClientResponseException respuesta) {
            return segunRespuesta(respuesta.getStatusCode().value(), respuesta.getResponseBodyAsString(), e);
        }
        return new FalloGeneracion(FalloGeneracion.Tipo.MOTOR, String.valueOf(causa.getMessage()), e);
    }

    private static FalloGeneracion segunRespuesta(int estado, String cuerpo, Throwable causa) {
        String texto = cuerpo.toLowerCase(Locale.ROOT);
        FalloGeneracion.Tipo tipo;
        if (estado == 503) {
            tipo = FalloGeneracion.Tipo.COLA_LLENA;
        } else if (estado == 404) {
            tipo = FalloGeneracion.Tipo.MODELO_NO_ESTA;
        } else if (texto.contains("memory") || texto.contains("terminated")) {
            tipo = FalloGeneracion.Tipo.SIN_MEMORIA;
        } else {
            tipo = FalloGeneracion.Tipo.MOTOR;
        }
        return new FalloGeneracion(tipo, "Ollama respondió " + estado + ": " + cuerpo, causa);
    }
}
