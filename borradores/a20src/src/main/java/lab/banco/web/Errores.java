package lab.banco.web;

import lab.banco.generacion.FalloGeneracion;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.ProblemDetail;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.client.RestClientException;

/** Los fallos del motor como ProblemDetail (RFC 9457), con un campo "tipo" estable. */
@RestControllerAdvice
public class Errores {

    private static final Logger log = LoggerFactory.getLogger(Errores.class);

    @ExceptionHandler(FalloGeneracion.class)
    public ResponseEntity<ProblemDetail> generacion(FalloGeneracion e) {
        log.warn("generación fallida ({}): {}", e.tipo(), e.getMessage());
        var cuerpo = ProblemDetail.forStatusAndDetail(HttpStatus.valueOf(e.tipo().estado()), detalle(e));
        cuerpo.setProperty("tipo", e.tipo().name());
        var respuesta = ResponseEntity.status(e.tipo().estado());
        if (e.tipo() == FalloGeneracion.Tipo.COLA_LLENA) {
            respuesta.header(HttpHeaders.RETRY_AFTER, "5");
        }
        return respuesta.body(cuerpo);
    }

    @ExceptionHandler(RestClientException.class)
    public ProblemDetail administracion(RestClientException e) {
        log.warn("Ollama no respondió a una llamada de administración", e);
        return ProblemDetail.forStatusAndDetail(HttpStatus.BAD_GATEWAY, "Ollama no respondió");
    }

    /** El cuerpo crudo de Ollama queda en el log; al cliente solo le llega una frase. */
    private static String detalle(FalloGeneracion e) {
        return switch (e.tipo()) {
            case COLA_LLENA -> "El motor tiene la cola llena. Reintenta en unos segundos.";
            case SIN_MEMORIA -> "El motor no tiene memoria para ese modelo.";
            case MOTOR_CAIDO -> "El motor no está disponible.";
            case PLAZO -> "La generación superó el plazo.";
            case MODELO_NO_ESTA -> "Ese modelo no está descargado.";
            case MOTOR -> "El motor falló.";
        };
    }
}
