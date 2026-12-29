package lab.pasarela.worker;

import java.util.ArrayList;
import java.util.List;

import lab.pasarela.payment.Payment;
import lab.pasarela.provider.Provider;

/** La versión tradicional: una consulta, esperar, la siguiente. */
public class SequentialLookup implements Lookup {

    private final Provider provider;

    public SequentialLookup(Provider provider) {
        this.provider = provider;
    }

    @Override
    public List<Looked> lookup(List<Payment> payments) {
        List<Looked> out = new ArrayList<>(payments.size());
        for (Payment p : payments) {
            try {
                out.add(new Looked(p, provider.retrieve(p.providerId()), null));
            } catch (RuntimeException e) {
                out.add(new Looked(p, null, e.getMessage()));
            }
        }
        return out;
    }
}
