package lab.pasarela.provider;

import java.time.Instant;
import java.util.List;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import lab.pasarela.payment.Payment;

/**
 * Solo para el experimento: la primera vez que se cobra cada pago, el cobro SÍ llega a Stripe y la respuesta
 * se "pierde". Es el timeout que no se puede provocar a voluntad desde fuera.
 */
public class ChaosProvider implements Provider {

    private static final Logger log = LoggerFactory.getLogger(ChaosProvider.class);

    private final Provider real;
    private final Set<UUID> lost = ConcurrentHashMap.newKeySet();

    public ChaosProvider(Provider real) {
        this.real = real;
    }

    @Override
    public ProviderPayment charge(Payment payment) {
        ProviderPayment result = real.charge(payment);
        if (lost.add(payment.id())) {
            log.warn("CAOS: Stripe respondió {} para el pago {} y la respuesta se pierde",
                    result.outcome(), payment.id());
            throw new ProviderException(ProviderException.Kind.UNKNOWN, "respuesta perdida", null);
        }
        return result;
    }

    @Override
    public ProviderPayment retrieve(String providerId) {
        return real.retrieve(providerId);
    }

    @Override
    public List<ProviderPayment> list(Instant from, Instant to) {
        return real.list(from, to);
    }

    @Override
    public ProviderPayment refund(Payment payment) {
        return real.refund(payment);
    }
}
