package lab.pedidos;

import static org.assertj.core.api.Assertions.assertThat;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

import lab.pedidos.courier.Dispatcher;

class DispatchTest extends IntegrationTest {

    @Autowired
    private Dispatcher dispatcher;

    @Test
    void picksTheNearestFreeCourier() {
        courier("diana", 3);
        courier("carlos", 1);
        assertThat(dispatcher.assign(paidOrder("ana"))).contains("carlos");
        assertThat(dispatcher.assign(paidOrder("beto"))).contains("diana");
    }

    @Test
    void theSecondOrderWaitsUntilTheCourierDelivers() {
        courier("carlos", 1);
        long first = paidOrder("ana");
        long second = paidOrder("beto");

        assertThat(dispatcher.assign(first)).contains("carlos");
        assertThat(dispatcher.assign(second)).isEmpty();
        assertThat(status(second)).isEqualTo("PAID");

        orders.pickUp(first, "carlos");
        orders.deliver(first, "carlos");

        assertThat(dispatcher.assign(second)).contains("carlos");
    }

    @Test
    void aSilentCourierGetsNoOrders() {
        courier("carlos", 1);
        // Como si la última señal hubiera llegado hace una hora.
        redis.opsForZSet().add("couriers:seen", "carlos", System.currentTimeMillis() - 3_600_000);

        assertThat(dispatcher.assign(paidOrder("ana"))).isEmpty();
        assertThat(redis.opsForZSet().score("couriers:seen", "carlos")).isNull();
    }

    @Test
    void repeatingAnAssignmentChangesNothing() {
        courier("carlos", 1);
        courier("diana", 2);
        long id = paidOrder("ana");
        dispatcher.assign(id);

        assertThat(dispatcher.assign(id)).isEmpty();
        assertThat(count("SELECT count(*) FROM couriers WHERE order_id IS NOT NULL")).isEqualTo(1);
    }
}
