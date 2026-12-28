package lab.pasarela.payment;

import java.util.UUID;

public record Payment(UUID id, long merchantId, String orderRef, long amount, String currency,
                      String paymentMethod, PaymentStatus status, String providerId, String failureCode) {
}
