package lab.pedidos.order;

import java.util.List;
import java.util.Map;
import java.util.TreeMap;

import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import lab.pedidos.web.ApiError;

@Service
public class OrderService {

    private final JdbcClient jdbc;
    private final Outbox outbox;

    public OrderService(JdbcClient jdbc, Outbox outbox) {
        this.jdbc = jdbc;
        this.outbox = outbox;
    }

    public record Item(long dishId, int quantity) {
    }

    private record Priced(long dishId, int quantity, int priceCents) {
    }

    /** El precio lo pone el servidor leyendo la base, no la caché ni el navegador. */
    @Transactional
    public Order create(String customer, List<Item> items) {
        if (items == null || items.isEmpty() || items.size() > 20) {
            throw ApiError.badRequest("Un pedido lleva entre 1 y 20 platos");
        }
        Map<Long, Integer> wanted = new TreeMap<>();
        items.forEach(i -> wanted.merge(i.dishId(), i.quantity(), Integer::sum));
        List<Priced> priced = wanted.entrySet().stream().map(e -> {
            if (e.getValue() < 1 || e.getValue() > 20) {
                throw ApiError.badRequest("La cantidad va de 1 a 20");
            }
            int price = jdbc.sql("SELECT price_cents FROM dishes WHERE id = :id AND available")
                    .param("id", e.getKey()).query(Integer.class).optional()
                    .orElseThrow(() -> ApiError.conflict("unavailable", "Un plato ya no está disponible"));
            return new Priced(e.getKey(), e.getValue(), price);
        }).toList();
        int total = priced.stream().mapToInt(p -> p.priceCents() * p.quantity()).sum();
        long id = jdbc.sql("INSERT INTO orders (customer_id, total_cents) VALUES (:c, :t) RETURNING id")
                .param("c", customer).param("t", total).query(Long.class).single();
        priced.forEach(p -> jdbc.sql("""
                        INSERT INTO order_items (order_id, dish_id, quantity, price_cents)
                        VALUES (:o, :d, :q, :p)
                        """).param("o", id).param("d", p.dishId()).param("q", p.quantity())
                .param("p", p.priceCents()).update());
        return find(id);
    }

    public Order find(long id) {
        return jdbc.sql("""
                        SELECT id, customer_id, total_cents, status, courier_id, version FROM orders WHERE id = :id
                        """).param("id", id).query(Order.class).optional()
                .orElseThrow(() -> ApiError.notFound("El pedido"));
    }

    /** Un pedido ajeno responde igual que uno que no existe: así no se descubre cuáles hay (M80). */
    public Order findFor(long id, String user) {
        Order order = find(id);
        if (!order.customerId().equals(user) && !user.equals(order.courierId())) {
            throw ApiError.notFound("El pedido");
        }
        return order;
    }

    @Transactional
    public Order pickUp(long id, String courier) {
        return advance(id, courier, "ASSIGNED", "PICKED_UP", "order.picked_up");
    }

    @Transactional
    public Order deliver(long id, String courier) {
        Order order = advance(id, courier, "PICKED_UP", "DELIVERED", "order.delivered");
        jdbc.sql("UPDATE couriers SET order_id = NULL WHERE id = :c AND order_id = :o")
                .param("c", courier).param("o", id).update();
        return order;
    }

    /** Un UPDATE condicional: solo avanza desde el estado esperado y por su repartidor. */
    private Order advance(long id, String courier, String from, String to, String event) {
        int rows = jdbc.sql("""
                        UPDATE orders SET status = :to, version = version + 1
                        WHERE id = :id AND courier_id = :courier AND status = :from
                        """).param("to", to).param("from", from).param("id", id).param("courier", courier).update();
        Order order = find(id);
        if (rows == 1) {
            outbox.add(id, event);
        } else if (!courier.equals(order.courierId())) {
            throw new ApiError(HttpStatus.FORBIDDEN, "not_yours", "El pedido no es tuyo");
        } else if (!order.status().equals(to)) {
            throw ApiError.conflict("bad_state", "El pedido está en " + order.status());
        }
        // Repetir la misma acción devuelve el pedido sin cambiar nada: el teléfono puede reintentar.
        return order;
    }
}
