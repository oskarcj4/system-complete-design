package lab.pasarela.worker;

import java.util.List;

import lab.pasarela.payment.Payment;
import lab.pasarela.provider.ProviderPayment;

/** Preguntar a Stripe, uno por uno, por los pagos que no vinieron en la lista del día. */
public interface Lookup {

    /** found es null cuando no se pudo consultar; error dice por qué. */
    record Looked(Payment payment, ProviderPayment found, String error) {
    }

    List<Looked> lookup(List<Payment> payments);
}
