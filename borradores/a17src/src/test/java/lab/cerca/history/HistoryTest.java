package lab.cerca.history;

import static org.assertj.core.api.Assertions.assertThat;

import java.time.Duration;
import java.time.Instant;
import java.util.List;

import lab.cerca.IntegrationTest;
import lab.cerca.geo.GeoPoint;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

class HistoryTest extends IntegrationTest {

    private static final Instant T0 = Instant.parse("2026-01-15T12:00:00Z");
    private static final GeoPoint HERE = new GeoPoint(4.6500, -74.0600);

    @Autowired private PositionStore store;

    private static Position at(int driver, int second) {
        return new Position(driver, HERE, T0.plusSeconds(second));
    }

    private Instant lastSeen(int driver) {
        return jdbc.sql("SELECT recorded_at FROM driver_last WHERE driver_id = ?").param(driver)
                .query(java.time.OffsetDateTime.class).single().toInstant();
    }

    @Test
    void aFlushWritesHistoryAndLastPosition() {
        writer.offer(at(1, 0));
        writer.offer(at(1, 5));
        writer.offer(at(2, 1));
        writer.flushNow();

        assertThat(count("driver_history")).isEqualTo(3);
        assertThat(count("driver_last")).isEqualTo(2);
        assertThat(lastSeen(1)).isEqualTo(T0.plusSeconds(5));
    }

    @Test
    void writingTheSameBatchTwiceDoesNotDuplicate() {
        List<Position> batch = List.of(at(1, 0), at(2, 0));
        store.write(batch);
        store.write(batch);

        assertThat(count("driver_history")).isEqualTo(2);
    }

    @Test
    void anOlderPositionDoesNotOverwriteTheLastOne() {
        store.write(List.of(at(1, 10)));
        store.write(List.of(at(1, 3)));

        assertThat(lastSeen(1)).isEqualTo(T0.plusSeconds(10));
        assertThat(count("driver_history")).isEqualTo(2);
    }

    @Test
    void aBadRowIsDiscardedAndTheRestIsWritten() {
        long before = writer.stats().discarded();
        writer.offer(at(1, 0));
        writer.offer(at(999, 0));   // no existe en drivers: viola la clave foránea
        writer.offer(at(2, 0));
        writer.flushNow();

        assertThat(count("driver_history")).isEqualTo(2);
        assertThat(writer.stats().discarded() - before).isEqualTo(1);
    }

    @Test
    void aFullBufferRejectsInsteadOfBlocking() {
        BatchWriter small = new BatchWriter(store, 2, 10, Duration.ofSeconds(1), false,
                Thread.ofPlatform().factory());

        assertThat(small.offer(at(1, 0))).isTrue();
        assertThat(small.offer(at(1, 1))).isTrue();
        assertThat(small.offer(at(1, 2))).isFalse();
        assertThat(small.stats().rejected()).isEqualTo(1);
    }
}
