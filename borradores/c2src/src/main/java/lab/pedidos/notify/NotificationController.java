package lab.pedidos.notify;

import java.security.Principal;
import java.util.List;

import org.springframework.context.annotation.Profile;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@Profile("api")
public class NotificationController {

    private final JdbcClient jdbc;

    public NotificationController(JdbcClient jdbc) {
        this.jdbc = jdbc;
    }

    record Notice(long eventId, long orderId, String message) {
    }

    @GetMapping("/notifications")
    List<Notice> mine(Principal user) {
        return jdbc.sql("""
                        SELECT event_id, order_id, message FROM notifications
                        WHERE customer_id = :c ORDER BY event_id DESC LIMIT 50
                        """).param("c", user.getName()).query(Notice.class).list();
    }
}
