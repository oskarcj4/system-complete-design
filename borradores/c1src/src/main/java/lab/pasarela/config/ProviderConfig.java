package lab.pasarela.config;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Profile;

import com.stripe.StripeClient;

import lab.pasarela.PasarelaProps;
import lab.pasarela.provider.ChaosProvider;
import lab.pasarela.provider.Provider;
import lab.pasarela.provider.StripeProvider;

@Configuration
@Profile({"api", "worker"})
public class ProviderConfig {

    @Bean
    Provider provider(PasarelaProps props) {
        String key = props.stripe().apiKey();
        if (key == null || !(key.startsWith("sk_test_") || key.startsWith("rk_test_"))) {
            throw new IllegalStateException("STRIPE_API_KEY tiene que ser una clave de prueba (rk_test_ o sk_test_)");
        }
        StripeClient client = StripeClient.builder()
                .setApiKey(key)
                // En milisegundos. Peor caso con un reintento: unos 40 s; el lease de la clave dura 60 s.
                .setConnectTimeout(5_000)
                .setReadTimeout(15_000)
                // El SDK reintenta una vez los errores de red, con la misma Idempotency-Key.
                .setMaxNetworkRetries(1)
                .build();
        Provider stripe = new StripeProvider(client);
        return props.chaos().loseResponse() ? new ChaosProvider(stripe) : stripe;
    }
}
