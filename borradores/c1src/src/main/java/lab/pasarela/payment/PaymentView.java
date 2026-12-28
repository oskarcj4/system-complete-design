package lab.pasarela.payment;

import java.util.UUID;

/** Lo que ve el comercio. El payment_method y el id de Stripe no salen. */
public record PaymentView(UUID id, String order_ref, long amount, String currency, String status,
                          String failure_code) {

    public static PaymentView of(Payment p) {
        return new PaymentView(p.id(), p.orderRef(), p.amount(), p.currency(), p.status().db(), p.failureCode());
    }
}
