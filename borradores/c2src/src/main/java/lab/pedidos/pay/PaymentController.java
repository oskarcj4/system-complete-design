package lab.pedidos.pay;

import java.security.Principal;
import java.util.Map;

import org.springframework.context.annotation.Profile;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RestController;

@RestController
@Profile("api")
public class PaymentController {

    private final PaymentService payments;

    public PaymentController(PaymentService payments) {
        this.payments = payments;
    }

    record PayRequest(String token) {
    }

    @PostMapping("/orders/{id}/pay")
    ResponseEntity<Map<String, Object>> pay(Principal user, @PathVariable long id,
                                            @RequestHeader(value = "Idempotency-Key", required = false) String key,
                                            @RequestBody PayRequest body) {
        PaymentService.Payment p = payments.pay(id, user.getName(), key, body.token());
        HttpStatus status = switch (p.status()) {
            case "SUCCEEDED" -> HttpStatus.OK;
            case "DECLINED" -> HttpStatus.PAYMENT_REQUIRED;
            default -> HttpStatus.ACCEPTED;
        };
        return ResponseEntity.status(status).body(Map.of("paymentId", p.id(), "status", p.status()));
    }
}
