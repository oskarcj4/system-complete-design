package lab.pedidos;

import static org.assertj.core.api.Assertions.assertThat;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

import lab.pedidos.notify.NotificationConsumer;
import lab.pedidos.notify.OutboxRelay;

class NotificationTest extends IntegrationTest {

    @Autowired
    private OutboxRelay relay;
    @Autowired
    private NotificationConsumer consumer;

    private long notices() {
        return count("SELECT count(*) FROM notifications");
    }

    @Test
    void anEventPublishedTwiceLeavesOneNotice() {
        paidOrder("ana");
        relay.publishPending();
        consumer.poll();
        assertThat(notices()).isEqualTo(1);

        // El relay murió después del XADD y antes del commit: al volver, publica otra vez.
        jdbc.sql("UPDATE outbox SET published_at = NULL").update();
        assertThat(relay.publishPending()).isEqualTo(1);
        consumer.poll();

        assertThat(notices()).isEqualTo(1);
    }

    @Test
    void eventsWaitWhileNobodyConsumes() {
        paidOrder("ana");
        paidOrder("beto");
        relay.publishPending();
        assertThat(redis.opsForStream().size("events")).isEqualTo(2);
        assertThat(notices()).isZero();

        consumer.poll();

        assertThat(notices()).isEqualTo(2);
        assertThat(redis.opsForStream().size("events")).isZero();
    }
}
