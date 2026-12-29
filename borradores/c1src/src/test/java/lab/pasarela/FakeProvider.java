package lab.pasarela;

import java.time.Instant;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.AtomicInteger;

import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Primary;

import lab.pasarela.payment.Payment;
import lab.pasarela.provider.Provider;
import lab.pasarela.provider.ProviderException;
import lab.pasarela.provider.ProviderPayment;
import lab.pasarela.provider.ProviderPayment.Outcome;

/** Stripe de mentira, solo para probar. Imita lo que importa: la misma clave devuelve el mismo cobro. */
public class FakeProvider implements Provider {

    public final Map<UUID, ProviderPayment> charges = new ConcurrentHashMap<>();
    public final AtomicInteger created = new AtomicInteger();
    /** true: el cobro ocurre y la respuesta se pierde. */
    public volatile boolean loseResponse;
    /** Se ejecuta dentro de list(), para detener una conciliación a la mitad. */
    public volatile Runnable beforeList = () -> { };

    public void reset() {
        charges.clear();
        created.set(0);
        loseResponse = false;
        beforeList = () -> { };
    }

    @Override
    public ProviderPayment charge(Payment p) {
        ProviderPayment result = charges.computeIfAbsent(p.id(), id -> {
            created.incrementAndGet();
            boolean declined = "pm_card_chargeDeclined".equals(p.paymentMethod());
            return new ProviderPayment("pi_" + id, id, p.amount(), p.currency(),
                    declined ? Outcome.FAILED : Outcome.SUCCEEDED, declined ? "card_declined" : null, 0);
        });
        if (loseResponse) {
            throw new ProviderException(ProviderException.Kind.UNKNOWN, "timeout", null);
        }
        return result;
    }

    @Override
    public ProviderPayment retrieve(String providerId) {
        return charges.values().stream().filter(c -> c.providerId().equals(providerId)).findFirst().orElseThrow();
    }

    @Override
    public List<ProviderPayment> list(Instant from, Instant to) {
        beforeList.run();
        return List.copyOf(charges.values());
    }

    @Override
    public ProviderPayment refund(Payment p) {
        return charges.computeIfPresent(p.id(), (id, c) -> new ProviderPayment(c.providerId(), id, c.amount(),
                c.currency(), c.outcome(), null, c.amount()));
    }

    @TestConfiguration(proxyBeanMethods = false)
    public static class Config {

        @Bean
        @Primary
        FakeProvider fakeProvider() {
            return new FakeProvider();
        }
    }
}
