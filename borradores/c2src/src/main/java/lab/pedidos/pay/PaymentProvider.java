package lab.pedidos.pay;

import java.util.Optional;

/**
 * Lo que la app necesita de una pasarela. La condición que importa: cobrar dos veces con la misma
 * providerKey cobra una sola vez y devuelve el mismo resultado.
 */
public interface PaymentProvider {

    /** true: cobrado. false: rechazado. Lanza ProviderTimeout si no se sabe qué pasó. */
    boolean charge(String providerKey, int amountCents, String token);

    /** Qué pasó con un cobro, si el proveedor lo conoce. */
    Optional<Boolean> lookup(String providerKey);

    class ProviderTimeout extends RuntimeException {
        public ProviderTimeout() {
            super("El proveedor no contestó a tiempo");
        }
    }
}
