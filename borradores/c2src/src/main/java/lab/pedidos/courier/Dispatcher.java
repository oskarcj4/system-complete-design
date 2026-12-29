package lab.pedidos.courier;

import java.util.List;
import java.util.Optional;

import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Component;
import org.springframework.transaction.support.TransactionTemplate;

import lab.pedidos.order.Order;
import lab.pedidos.order.OrderService;
import lab.pedidos.order.Outbox;
import lab.pedidos.tracking.Publisher;

/**
 * Reparte pedidos pagados. Redis propone a quién; PostgreSQL decide. El repartidor se toma con un UPDATE
 * condicional: si otro lo tomó antes, la base cambia cero filas y se prueba con el siguiente.
 */
@Component
public class Dispatcher {

    private final JdbcClient jdbc;
    private final TransactionTemplate tx;
    private final Positions positions;
    private final OrderService orders;
    private final Outbox outbox;
    private final Publisher publisher;

    public Dispatcher(JdbcClient jdbc, TransactionTemplate tx, Positions positions, OrderService orders,
                      Outbox outbox, Publisher publisher) {
        this.jdbc = jdbc;
        this.tx = tx;
        this.positions = positions;
        this.orders = orders;
        this.outbox = outbox;
        this.publisher = publisher;
    }

    /** Los pedidos que esperan repartidor, el que pagó primero delante. */
    public List<Long> waiting() {
        return jdbc.sql("SELECT id FROM orders WHERE status = 'PAID' ORDER BY paid_at, id LIMIT 50")
                .query(Long.class).list();
    }

    /** Devuelve el repartidor asignado, o vacío si no había ninguno o el pedido ya lo atiende otro. */
    public Optional<String> assign(long orderId) {
        // Redis se consulta antes de abrir la transacción: ningún bloqueo de la base espera a la red.
        List<String> candidates = positions.nearest();
        if (candidates.isEmpty()) {
            return Optional.empty();
        }
        Order assigned = tx.execute(s -> claim(orderId, candidates));
        if (assigned == null) {
            return Optional.empty();
        }
        publisher.status(assigned);
        return Optional.of(assigned.courierId());
    }

    private Order claim(long orderId, List<String> candidates) {
        // SKIP LOCKED: si otra instancia tiene este pedido, no se espera, se pasa al siguiente.
        boolean mine = jdbc.sql("SELECT id FROM orders WHERE id = :id AND status = 'PAID' FOR UPDATE SKIP LOCKED")
                .param("id", orderId).query(Long.class).optional().isPresent();
        if (!mine) {
            return null;
        }
        for (String courier : candidates) {
            int taken = jdbc.sql("""
                    UPDATE couriers SET order_id = :order
                    WHERE id = :courier AND available AND order_id IS NULL
                    """).param("order", orderId).param("courier", courier).update();
            if (taken == 1) {
                jdbc.sql("""
                        UPDATE orders SET status = 'ASSIGNED', courier_id = :courier, version = version + 1
                        WHERE id = :order
                        """).param("courier", courier).param("order", orderId).update();
                outbox.add(orderId, "order.assigned");
                return orders.find(orderId);
            }
        }
        return null;
    }
}
