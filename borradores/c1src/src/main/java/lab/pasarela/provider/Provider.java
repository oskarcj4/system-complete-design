package lab.pasarela.provider;

import java.time.Instant;
import java.util.List;

import lab.pasarela.payment.Payment;

/** Lo que la pasarela necesita del proveedor. En las pruebas lo reemplaza FakeProvider. */
public interface Provider {

    ProviderPayment charge(Payment payment);

    ProviderPayment retrieve(String providerId);

    /** Todos los cobros creados en [from, to): la otra columna de la conciliación. */
    List<ProviderPayment> list(Instant from, Instant to);

    ProviderPayment refund(Payment payment);
}
