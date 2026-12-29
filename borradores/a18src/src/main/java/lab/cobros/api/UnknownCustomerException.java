package lab.cobros.api;

import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.ResponseStatus;

@ResponseStatus(HttpStatus.NOT_FOUND)
public class UnknownCustomerException extends RuntimeException {

    UnknownCustomerException(String id) {
        super("no existe el cliente " + id);
    }
}
