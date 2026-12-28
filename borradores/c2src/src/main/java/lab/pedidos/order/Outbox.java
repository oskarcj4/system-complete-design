package lab.pedidos.order;

import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Component;

/** Anota un evento. Se llama siempre dentro de la transacción que cambia el pedido: o quedan los dos o ninguno. */
@Component
public class Outbox {

    private final JdbcClient jdbc;

    public Outbox(JdbcClient jdbc) {
        this.jdbc = jdbc;
    }

    public void add(long orderId, String type) {
        jdbc.sql("INSERT INTO outbox (order_id, type) VALUES (:order, :type)")
                .param("order", orderId).param("type", type).update();
    }
}
