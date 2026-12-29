package lab.pasarela;

import java.util.UUID;

import org.junit.jupiter.api.BeforeEach;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.context.annotation.Import;
import org.springframework.http.MediaType;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.assertj.MockMvcTester;
import org.springframework.test.web.servlet.assertj.MvcTestResult;

import com.jayway.jsonpath.JsonPath;

/**
 * Los tres perfiles en un solo contexto, contra un PostgreSQL real. La app entra como superusuario del
 * contenedor (los permisos por rol los prueba LedgerTest), nada corre solo y Stripe es FakeProvider.
 */
@SpringBootTest(properties = {
        "pasarela.background=false",
        "spring.flyway.enabled=true",
        "pasarela.stripe.api-key=sk_test_falsa",
        "pasarela.stripe.webhook-secret=whsec_secreto_de_prueba",
        "pasarela.admin-token=admin-de-prueba"})
@ActiveProfiles({"api", "worker", "tienda"})
@AutoConfigureMockMvc
@Import({TestcontainersConfig.class, FakeProvider.Config.class})
public abstract class IntegrationTest {

    protected static final String NORTE = "Bearer tk_demo_norte";
    protected static final String SUR = "Bearer tk_demo_sur";

    @Autowired
    protected MockMvcTester mvc;
    @Autowired
    protected JdbcClient jdbc;
    @Autowired
    protected FakeProvider stripe;

    @BeforeEach
    protected void cleanSlate() {
        // TRUNCATE no dispara los triggers de fila: solo el dueño puede hacerlo, y ningún rol de la app lo es.
        jdbc.sql("""
                TRUNCATE payments, idempotency_keys, ledger_tx, ledger_entries, webhook_deliveries,
                         provider_events, reconciliation_runs, reconciliation_items, shop_inbox""").update();
        stripe.reset();
    }

    protected static String body(long amount, String paymentMethod) {
        return "{\"order_ref\":\"pedido-1\",\"amount\":" + amount + ",\"currency\":\"usd\",\"payment_method\":\""
                + paymentMethod + "\"}";
    }

    protected MvcTestResult pay(String auth, UUID key, String body) {
        return mvc.post().uri("/v1/payments")
                .header("Authorization", auth)
                .header("Idempotency-Key", key.toString())
                .contentType(MediaType.APPLICATION_JSON).content(body)
                .exchange();
    }

    protected static String json(MvcTestResult result, String path) {
        try {
            return String.valueOf((Object) JsonPath.read(result.getResponse().getContentAsString(), path));
        } catch (java.io.UnsupportedEncodingException e) {
            throw new IllegalStateException(e);
        }
    }

    protected long count(String table) {
        return jdbc.sql("SELECT count(*) FROM " + table).query(Long.class).single();
    }

    protected long balanceOf(String account) {
        return jdbc.sql("SELECT coalesce(sum(amount), 0)::bigint FROM ledger_entries WHERE account_id = :a")
                .param("a", account).query(Long.class).single();
    }
}
