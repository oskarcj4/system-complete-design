package lab.pasarela.provider;

import java.util.UUID;

/** Un PaymentIntent, visto por nosotros. paymentId sale de la metadata: es nuestro id (o null si no es nuestro). */
public record ProviderPayment(String providerId, UUID paymentId, long amount, String currency, Outcome outcome,
                              String failureCode, long refunded) {

    public enum Outcome { SUCCEEDED, FAILED, PENDING }
}
