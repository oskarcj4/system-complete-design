package lab.chat.web;

import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.ProblemDetail;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

/** Los errores salen como problem+json aunque la persona haya pedido un stream. */
@RestControllerAdvice
class ApiErrors {

    @ExceptionHandler(ApiException.class)
    ResponseEntity<ProblemDetail> handle(ApiException e) {
        ProblemDetail body = ProblemDetail.forStatusAndDetail(e.status, e.getMessage());
        body.setProperty("code", e.code);
        var response = ResponseEntity.status(e.status).contentType(MediaType.APPLICATION_PROBLEM_JSON);
        if (e.retryAfter != null) {
            response.header(HttpHeaders.RETRY_AFTER, e.retryAfter.toString());
        }
        return response.body(body);
    }
}
