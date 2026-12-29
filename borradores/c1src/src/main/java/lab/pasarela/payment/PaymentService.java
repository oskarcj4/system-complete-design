package lab.pasarela.payment;

import java.util.UUID;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.context.annotation.Profile;
import org.springframework.stereotype.Service;
import org.springframework.transaction.support.TransactionTemplate;

import lab.pasarela.provider.Provider;
import lab.pasarela.provider.ProviderException;
import lab.pasarela.provider.ProviderPayment;

/**
 * El único lugar donde un pago cambia de estado. La API, el webhook de Stripe, el resolver y la conciliación
 * pasan por apply(): da igual quién llegue primero o cuántas veces.
 */
@Service
@Profile({"api", "worker"})
public class PaymentService {

    private static final Logger log = LoggerFactory.getLogger(PaymentService.class);

    private final PaymentStore store;
    private final Ledger ledger;
    private final Outbox outbox;
    private final Provider provider;
    private final TransactionTemplate tx;

    public PaymentService(PaymentStore store, Ledger ledger, Outbox outbox, Provider provider,
                          TransactionTemplate tx) {
        this.store = store;
        this.ledger = ledger;
        this.outbox = outbox;
        this.provider = provider;
        this.tx = tx;
    }

    /** Cobra un pago abierto. Ninguna transacción queda abierta mientras se espera a Stripe. */
    public Payment execute(Payment p) {
        try {
            return apply(p.id(), provider.charge(p));
        } catch (ProviderException e) {
            return switch (e.kind()) {
                case UNKNOWN -> {
                    // No hubo respuesta: el cobro pudo ocurrir o no. Ni éxito ni fracaso.
                    store.markUnknown(p.id(), null);
                    yield store.get(p.id());
                }
                case REJECTED -> reject(p.id(), "rechazado_por_el_proveedor");
                case BUSY, CONFIG -> throw e;
            };
        }
    }

    public Payment apply(UUID id, ProviderPayment r) {
        return tx.execute(status -> {
            Payment p = store.lock(id);
            if (r.amount() != p.amount() || !r.currency().equals(p.currency())
                    || (p.providerId() != null && !p.providerId().equals(r.providerId()))) {
                log.error("Pago {}: lo que dice Stripe ({}) no coincide con lo nuestro. No se aplica.",
                        id, r.providerId());
                return p;
            }
            if (p.status().open()) {
                switch (r.outcome()) {
                    case SUCCEEDED -> {
                        store.succeed(id, r.providerId());
                        Payment done = store.get(id);
                        ledger.charge(done);
                        outbox.enqueue(done, "payment.succeeded");
                    }
                    case FAILED -> {
                        store.fail(id, r.providerId(), r.failureCode());
                        outbox.enqueue(store.get(id), "payment.failed");
                    }
                    case PENDING -> store.markUnknown(id, r.providerId());
                }
            }
            Payment now = store.get(id);
            if (now.status() == PaymentStatus.SUCCEEDED && r.refunded() == now.amount()) {
                store.refunded(id);
                Payment done = store.get(id);
                ledger.refund(done);
                outbox.enqueue(done, "payment.refunded");
            }
            return store.get(id);
        });
    }

    /** Reembolso total. Llamarlo dos veces devuelve lo mismo: la clave hacia Stripe sale del id del pago. */
    public Payment refund(Payment p) {
        if (p.status() == PaymentStatus.REFUNDED) {
            return p;
        }
        return apply(p.id(), provider.refund(p));
    }

    private Payment reject(UUID id, String code) {
        return tx.execute(status -> {
            if (store.lock(id).status().open()) {
                store.fail(id, null, code);
                outbox.enqueue(store.get(id), "payment.failed");
            }
            return store.get(id);
        });
    }
}
