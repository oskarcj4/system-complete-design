package lab.twitter.ids;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import java.util.concurrent.atomic.AtomicLong;

import org.junit.jupiter.api.Test;

/** Sin base ni Redis: el reloj es un número que la prueba mueve. */
class SnowflakeTest {

    private final AtomicLong clock = new AtomicLong(1_800_000_000_000L);

    @Test
    void elIdGuardaElMomentoElWorkerYLaSecuencia() {
        Snowflake ids = new Snowflake(7, clock::get, 5, 0);

        long first = ids.next();
        long second = ids.next();

        assertThat(Snowflake.millisOf(first)).isEqualTo(clock.get());
        assertThat(Snowflake.workerOf(first)).isEqualTo(7);
        assertThat(Snowflake.sequenceOf(first)).isZero();
        assertThat(Snowflake.sequenceOf(second)).isOne();
        assertThat(second).isGreaterThan(first);
    }

    @Test
    void conElRelojAtrasNoEmite() {
        Snowflake ids = new Snowflake(1, clock::get, 5, 0);
        ids.next();
        clock.addAndGet(-1_000);

        assertThatThrownBy(ids::next).isInstanceOf(ClockBackwardsException.class);
    }

    @Test
    void noRepiteElTiempoDelDuenoAnteriorDelIdDeWorker() {
        Snowflake ids = new Snowflake(1, clock::get, 5, clock.get() + 60_000);

        assertThatThrownBy(ids::next).isInstanceOf(ClockBackwardsException.class);
    }

    @Test
    void laVersionSinLocksDaLosMismosIds() {
        Snowflake locked = new Snowflake(3, clock::get, 5, 0);
        AtomicSnowflake atomic = new AtomicSnowflake(3, clock::get, 5, 0);

        for (int i = 0; i < 100; i++) {
            assertThat(atomic.next()).isEqualTo(locked.next());
        }
    }
}
