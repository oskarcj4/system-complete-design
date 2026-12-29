package lab.pasarela.web;

import java.util.Map;
import java.util.UUID;

import org.springframework.context.annotation.Profile;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestAttribute;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RestController;

import lab.pasarela.idem.Begin;
import lab.pasarela.idem.IdempotencyKeys;
import lab.pasarela.payment.NewPayment;
import lab.pasarela.payment.Payment;
import lab.pasarela.payment.PaymentService;
import lab.pasarela.payment.PaymentStatus;
import lab.pasarela.payment.PaymentStore;
import lab.pasarela.payment.PaymentView;
import lab.pasarela.provider.ProviderException;
import tools.jackson.databind.json.JsonMapper;

@RestController
@Profile("api")
public class PaymentController {

    private final IdempotencyKeys keys;
    private final PaymentService payments;
    private final PaymentStore store;
    private final ReadRouter reads;
    private final JsonMapper json;

    public PaymentController(IdempotencyKeys keys, PaymentService payments, PaymentStore store, ReadRouter reads,
                             JsonMapper json) {
        this.keys = keys;
        this.payments = payments;
        this.store = store;
        this.reads = reads;
        this.json = json;
    }

    @PostMapping("/v1/payments")
    ResponseEntity<String> create(@RequestAttribute(Merchant.ATTRIBUTE) Merchant merchant,
                                  @RequestHeader("Idempotency-Key") UUID key,
                                  @RequestBody byte[] body) {
        NewPayment request = NewPaymentParser.parse(json, body);
        return switch (keys.begin(merchant.id(), key, request)) {
            case Begin.Mismatch m -> throw new ApiError(HttpStatus.UNPROCESSABLE_CONTENT, "IDEMPOTENCY_KEY_REUSED",
                    "Esa clave ya se usó con otro body");
            case Begin.InProgress p -> throw new ApiError(HttpStatus.CONFLICT, "IDEMPOTENCY_IN_PROGRESS",
                    "Otra request con esta clave está en curso");
            case Begin.Replay replay -> respond(replay.status(), replay.body(), true);
            case Begin.Run run -> run(merchant, key, run.paymentId());
        };
    }

    private ResponseEntity<String> run(Merchant merchant, UUID key, UUID paymentId) {
        Payment payment;
        try {
            payment = store.get(paymentId);
            if (payment.status().open()) {      // el webhook pudo resolverlo mientras tanto
                payment = payments.execute(payment);
            }
        } catch (ProviderException e) {
            keys.release(merchant.id(), key);
            throw providerError(e);
        } catch (RuntimeException e) {
            keys.release(merchant.id(), key);
            throw e;
        }
        String body = json.writeValueAsString(PaymentView.of(payment));
        if (payment.status().open()) {
            // Resultado desconocido: no se guarda como respuesta final. La misma clave vuelve a preguntar.
            keys.release(merchant.id(), key);
            return respond(202, body, false);
        }
        keys.finish(merchant.id(), key, 201, body);
        return respond(201, body, false);
    }

    @GetMapping("/v1/payments/{id}")
    ResponseEntity<PaymentView> get(@RequestAttribute(Merchant.ATTRIBUTE) Merchant merchant,
                                    @PathVariable UUID id,
                                    @RequestHeader(name = "Pasarela-Min-LSN", required = false) String minLsn) {
        var read = reads.payment(id, merchant.id(), minLsn);
        Payment p = read.value().orElseThrow(() -> notFound());
        return ResponseEntity.ok().header("Pasarela-Read-From", read.from()).body(PaymentView.of(p));
    }

    @GetMapping("/v1/balance")
    ResponseEntity<Map<String, Object>> balance(@RequestAttribute(Merchant.ATTRIBUTE) Merchant merchant,
            @RequestHeader(name = "Pasarela-Min-LSN", required = false) String minLsn) {
        var read = reads.balance(merchant.id(), minLsn);
        return ResponseEntity.ok().header("Pasarela-Read-From", read.from())
                .body(Map.of("amount", read.value(), "currency", "usd"));
    }

    @PostMapping("/v1/payments/{id}/refund")
    ResponseEntity<String> refund(@RequestAttribute(Merchant.ATTRIBUTE) Merchant merchant, @PathVariable UUID id) {
        Payment p = store.find(id, merchant.id()).orElseThrow(() -> notFound());
        if (p.status() != PaymentStatus.SUCCEEDED && p.status() != PaymentStatus.REFUNDED) {
            throw new ApiError(HttpStatus.CONFLICT, "NOT_REFUNDABLE", "Solo se reembolsa un pago aprobado");
        }
        try {
            p = payments.refund(p);
        } catch (ProviderException e) {
            throw providerError(e);
        }
        // 202: Stripe aceptó el reembolso pero todavía no lo confirma; la conciliación lo cierra.
        int status = p.status() == PaymentStatus.REFUNDED ? 200 : 202;
        return respond(status, json.writeValueAsString(PaymentView.of(p)), false);
    }

    private ResponseEntity<String> respond(int status, String body, boolean replayed) {
        var response = ResponseEntity.status(status)
                .contentType(MediaType.APPLICATION_JSON)
                .header("Pasarela-LSN", reads.currentLsn());
        if (replayed) {
            response.header("Idempotent-Replayed", "true");
        }
        return response.body(body);
    }

    private static ApiError notFound() {
        return new ApiError(HttpStatus.NOT_FOUND, "NOT_FOUND", "No existe ese pago");
    }

    private static ApiError providerError(ProviderException e) {
        return switch (e.kind()) {
            case BUSY -> new ApiError(HttpStatus.SERVICE_UNAVAILABLE, "PROVIDER_BUSY", "Reintenta en un momento");
            case CONFIG, REJECTED, UNKNOWN ->
                    new ApiError(HttpStatus.BAD_GATEWAY, "PROVIDER_ERROR", "El proveedor de pagos falló");
        };
    }
}
