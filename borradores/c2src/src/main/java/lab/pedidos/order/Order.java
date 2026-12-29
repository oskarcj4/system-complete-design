package lab.pedidos.order;

/** Un pedido. status: CREATED, PAID, ASSIGNED, PICKED_UP o DELIVERED. */
public record Order(long id, String customerId, int totalCents, String status, String courierId, int version) {
}
