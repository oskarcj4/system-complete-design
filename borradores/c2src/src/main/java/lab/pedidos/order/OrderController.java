package lab.pedidos.order;

import java.security.Principal;
import java.util.List;
import java.util.Map;

import org.springframework.context.annotation.Profile;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

import lab.pedidos.tracking.Publisher;
import lab.pedidos.tracking.WsTickets;

@RestController
@Profile("api")
public class OrderController {

    private final OrderService orders;
    private final WsTickets tickets;
    private final Publisher publisher;

    public OrderController(OrderService orders, WsTickets tickets, Publisher publisher) {
        this.orders = orders;
        this.tickets = tickets;
        this.publisher = publisher;
    }

    record NewOrder(List<OrderService.Item> items) {
    }

    @PostMapping("/orders")
    ResponseEntity<Order> create(Principal user, @RequestBody NewOrder body) {
        return ResponseEntity.status(HttpStatus.CREATED).body(orders.create(user.getName(), body.items()));
    }

    @GetMapping("/orders/{id}")
    Order get(Principal user, @PathVariable long id) {
        return orders.findFor(id, user.getName());
    }

    /** Un pase de 30 segundos y un solo uso para abrir el WebSocket de este pedido. */
    @PostMapping("/orders/{id}/ws-ticket")
    Map<String, String> ticket(Principal user, @PathVariable long id) {
        orders.findFor(id, user.getName());
        return Map.of("ticket", tickets.issue(id));
    }

    @PostMapping("/couriers/me/orders/{id}/pickup")
    Order pickUp(Principal user, @PathVariable long id) {
        Order order = orders.pickUp(id, user.getName());
        publisher.status(order);
        return order;
    }

    @PostMapping("/couriers/me/orders/{id}/deliver")
    Order deliver(Principal user, @PathVariable long id) {
        Order order = orders.deliver(id, user.getName());
        publisher.status(order);
        return order;
    }
}
