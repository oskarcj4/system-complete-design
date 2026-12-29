package lab.pedidos;

import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.user;

import java.util.List;
import java.util.UUID;

import org.junit.jupiter.api.BeforeEach;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.context.annotation.Import;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.http.MediaType;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.assertj.MockMvcTester;
import org.springframework.test.web.servlet.assertj.MvcTestResult;

import com.jayway.jsonpath.JsonPath;

import lab.pedidos.courier.Positions;
import lab.pedidos.order.OrderService;
import lab.pedidos.pay.PaymentService;

/**
 * La base de las pruebas: los tres papeles en un solo contexto y nada corre solo (background=false),
 * así cada prueba decide cuándo se reparte, se publica y se consume.
 */
@SpringBootTest(properties = {"app.background=false", "app.files.root=target/photos"})
@ActiveProfiles({"api", "worker", "files"})
@AutoConfigureMockMvc
@Import(TestcontainersConfig.class)
public abstract class IntegrationTest {

    @Autowired
    protected MockMvcTester mvc;
    @Autowired
    protected JdbcClient jdbc;
    @Autowired
    protected StringRedisTemplate redis;
    @Autowired
    protected OrderService orders;
    @Autowired
    protected PaymentService payments;
    @Autowired
    protected Positions positions;

    @BeforeEach
    protected void cleanSlate() {
        // En este orden por las claves foráneas. TRUNCATE ... CASCADE se llevaría también a los repartidores.
        jdbc.sql("UPDATE couriers SET order_id = NULL, available = false").update();
        for (String table : List.of("notifications", "payments", "provider_charges", "outbox", "order_items",
                "orders")) {
            jdbc.sql("DELETE FROM " + table).update();
        }
        jdbc.sql("DELETE FROM couriers WHERE id NOT IN ('carlos', 'diana')").update();
        jdbc.sql("UPDATE dishes SET price_cents = 6500 WHERE name = 'Pizza margarita'").update();
        redis.getConnectionFactory().getConnection().serverCommands().flushAll();
    }

    protected long pizza() {
        return jdbc.sql("SELECT id FROM dishes WHERE name = 'Pizza margarita'").query(Long.class).single();
    }

    protected long newOrder(String customer) {
        return orders.create(customer, List.of(new OrderService.Item(pizza(), 1))).id();
    }

    protected long paidOrder(String customer) {
        long id = newOrder(customer);
        payments.pay(id, customer, UUID.randomUUID().toString(), "tok_ok");
        return id;
    }

    /** Un repartidor disponible, a unos metros más al norte cuanto mayor sea step. */
    protected void courier(String id, int step) {
        jdbc.sql("""
                INSERT INTO couriers (id, available) VALUES (:id, true)
                ON CONFLICT (id) DO UPDATE SET available = true
                """).param("id", id).update();
        positions.update(id, 14.6349 + step * 0.001, -90.5069);
    }

    protected MvcTestResult pay(String customer, long orderId, String key, String token) {
        return mvc.post().uri("/orders/{id}/pay", orderId).with(user(customer).roles("CUSTOMER"))
                .header("X-Requested-With", "test").header("Idempotency-Key", key)
                .contentType(MediaType.APPLICATION_JSON).content("{\"token\": \"" + token + "\"}")
                .exchange();
    }

    protected static String read(MvcTestResult result, String path) {
        try {
            return JsonPath.read(result.getResponse().getContentAsString(), path).toString();
        } catch (java.io.UnsupportedEncodingException e) {
            throw new IllegalStateException(e);
        }
    }

    protected long count(String sql) {
        return jdbc.sql(sql).query(Long.class).single();
    }

    protected String status(long orderId) {
        return orders.find(orderId).status();
    }
}
