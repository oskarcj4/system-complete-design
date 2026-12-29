package lab.twitter.ids;

import java.util.Optional;
import java.util.UUID;

import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Component;

import lab.twitter.AppProps;

/** El id de worker no se configura a mano: se alquila en PostgreSQL, y dos procesos no pueden tener el mismo. */
@Component
public class WorkerIdLease {

    public record Lease(int workerId, long lastMs) {
    }

    private final JdbcClient jdbc;
    private final long leaseMs;
    private final UUID owner = UUID.randomUUID();

    public WorkerIdLease(JdbcClient jdbc, AppProps props) {
        this.jdbc = jdbc;
        this.leaseMs = props.snowflake().lease().toMillis();
    }

    /** Toma el primer id libre o vencido. Una sola sentencia: si dos procesos van por el mismo, gana uno. */
    public Lease acquire() {
        for (int attempt = 0; attempt < 1024; attempt++) {
            Optional<Lease> lease = jdbc.sql("""
                    INSERT INTO snowflake_workers AS w (worker_id, owner, expires_at)
                    SELECT n, :owner, clock_timestamp() + make_interval(secs => :ms / 1000.0)
                    FROM generate_series(0, 1023) AS n
                    WHERE NOT EXISTS (SELECT 1 FROM snowflake_workers s
                                      WHERE s.worker_id = n AND s.expires_at > clock_timestamp())
                    ORDER BY n LIMIT 1
                    ON CONFLICT (worker_id) DO UPDATE
                      SET owner = excluded.owner, expires_at = excluded.expires_at
                      WHERE w.expires_at <= clock_timestamp()
                    RETURNING worker_id, last_ms""")
                    .param("owner", owner).param("ms", leaseMs)
                    .query((rs, i) -> new Lease(rs.getInt(1), rs.getLong(2)))
                    .optional();
            if (lease.isPresent()) {
                return lease.get();
            }
        }
        throw new IllegalStateException("no quedan ids de worker libres");
    }

    /** Alarga el lease y anota hasta dónde llegó. false: otro proceso se quedó con el id. */
    public boolean renew(int workerId, long lastMs) {
        return jdbc.sql("""
                UPDATE snowflake_workers
                SET expires_at = clock_timestamp() + make_interval(secs => :ms / 1000.0),
                    last_ms = greatest(last_ms, :last)
                WHERE worker_id = :id AND owner = :owner""")
                .param("ms", leaseMs).param("last", lastMs).param("id", workerId).param("owner", owner)
                .update() == 1;
    }
}
