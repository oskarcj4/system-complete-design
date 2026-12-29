package lab.cerca.history;

import java.time.ZoneOffset;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;

import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Repository;
import org.springframework.transaction.support.TransactionTemplate;

@Repository
public class PositionStore {

    private static final String INSERT_HISTORY = """
            INSERT INTO driver_history (driver_id, recorded_at, pos)
            VALUES (?, ?, ST_SetSRID(ST_MakePoint(?, ?), 4326)::geography)
            ON CONFLICT (driver_id, recorded_at) DO NOTHING
            """;

    // El WHERE protege del desorden: una posición vieja nunca pisa a una más nueva.
    private static final String UPSERT_LAST = """
            INSERT INTO driver_last (driver_id, recorded_at, pos)
            VALUES (?, ?, ST_SetSRID(ST_MakePoint(?, ?), 4326)::geography)
            ON CONFLICT (driver_id) DO UPDATE
               SET recorded_at = EXCLUDED.recorded_at, pos = EXCLUDED.pos
             WHERE driver_last.recorded_at < EXCLUDED.recorded_at
            """;

    private final JdbcTemplate jdbc;
    private final TransactionTemplate tx;

    PositionStore(JdbcTemplate jdbc, TransactionTemplate tx) {
        this.jdbc = jdbc;
        this.tx = tx;
    }

    /** Todo el lote o nada. */
    public void write(List<Position> batch) {
        tx.executeWithoutResult(status -> {
            jdbc.batchUpdate(INSERT_HISTORY, batch.stream().map(PositionStore::row).toList());
            jdbc.batchUpdate(UPSERT_LAST, latestPerDriver(batch).stream().map(PositionStore::row).toList());
        });
    }

    /**
     * La más nueva de cada repartidor, ordenada por id. El orden importa: dos transacciones que
     * bloquean las mismas filas en el mismo orden se esperan, pero nunca se traban.
     */
    static List<Position> latestPerDriver(List<Position> batch) {
        Map<Integer, Position> latest = new TreeMap<>();
        for (Position p : batch) {
            latest.merge(p.driverId(), p, (a, b) -> a.recordedAt().isBefore(b.recordedAt()) ? b : a);
        }
        return List.copyOf(latest.values());
    }

    private static Object[] row(Position p) {
        return new Object[] {
                p.driverId(), p.recordedAt().atOffset(ZoneOffset.UTC), p.at().lon(), p.at().lat()};
    }
}
