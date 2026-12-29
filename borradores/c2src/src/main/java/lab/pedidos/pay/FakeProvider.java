package lab.pedidos.pay;

import java.util.Optional;

import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Component;

/**
 * La pasarela simulada. El token decide qué pasa: tok_ok cobra, tok_declined rechaza y tok_timeout cobra
 * pero no contesta, que es el caso que obliga a diseñar todo lo demás.
 */
@Component
public class FakeProvider implements PaymentProvider {

    private final JdbcClient jdbc;

    public FakeProvider(JdbcClient jdbc) {
        this.jdbc = jdbc;
    }

    @Override
    public boolean charge(String providerKey, int amountCents, String token) {
        boolean approved = !"tok_declined".equals(token);
        // La clave primaria hace la idempotencia: el segundo INSERT no hace nada.
        int fresh = jdbc.sql("""
                INSERT INTO provider_charges (provider_key, amount_cents, approved) VALUES (:k, :a, :ok)
                ON CONFLICT (provider_key) DO NOTHING
                """).param("k", providerKey).param("a", amountCents).param("ok", approved).update();
        if (fresh == 1 && "tok_timeout".equals(token)) {
            throw new ProviderTimeout();
        }
        return lookup(providerKey).orElseThrow();
    }

    @Override
    public Optional<Boolean> lookup(String providerKey) {
        return jdbc.sql("SELECT approved FROM provider_charges WHERE provider_key = :k")
                .param("k", providerKey).query(Boolean.class).optional();
    }
}
