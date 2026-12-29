package lab.pedidos.web;

import org.springframework.http.HttpStatus;

/** Un error con su código HTTP y una clave corta que el cliente puede comparar. */
public class ApiError extends RuntimeException {

    private final HttpStatus status;
    private final String code;

    public ApiError(HttpStatus status, String code, String message) {
        super(message);
        this.status = status;
        this.code = code;
    }

    public HttpStatus status() {
        return status;
    }

    public String code() {
        return code;
    }

    public static ApiError notFound(String what) {
        return new ApiError(HttpStatus.NOT_FOUND, "not_found", what + " no existe");
    }

    public static ApiError badRequest(String message) {
        return new ApiError(HttpStatus.BAD_REQUEST, "bad_request", message);
    }

    public static ApiError conflict(String code, String message) {
        return new ApiError(HttpStatus.CONFLICT, code, message);
    }
}
