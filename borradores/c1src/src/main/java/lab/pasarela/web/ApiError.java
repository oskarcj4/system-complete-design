package lab.pasarela.web;

import org.springframework.http.HttpStatus;

public class ApiError extends RuntimeException {

    final HttpStatus status;
    final String code;

    public ApiError(HttpStatus status, String code, String message) {
        super(message);
        this.status = status;
        this.code = code;
    }
}
