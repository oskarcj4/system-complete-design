package lab.chat.web;

import org.springframework.http.HttpStatus;

public class ApiException extends RuntimeException {

    final HttpStatus status;
    final String code;
    final Integer retryAfter;

    ApiException(HttpStatus status, String code, String detail, Integer retryAfter) {
        super(detail);
        this.status = status;
        this.code = code;
        this.retryAfter = retryAfter;
    }
}
