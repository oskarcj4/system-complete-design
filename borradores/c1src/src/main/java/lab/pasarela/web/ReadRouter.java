package lab.pasarela.web;

import java.util.Optional;
import java.util.UUID;
import java.util.function.Function;
import java.util.regex.Pattern;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.context.annotation.Profile;
import org.springframework.dao.DataAccessException;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Component;

import lab.pasarela.config.ReplicaDb;
import lab.pasarela.payment.Payment;
import lab.pasarela.payment.PaymentStore;

/**
 * Leer lo que escribiste con réplicas. Cada escritura devuelve la posición del WAL (LSN) del primario; quien la
 * manda de vuelta solo recibe datos de una réplica que ya aplicó hasta ahí.
 */
@Component
@Profile("api")
public class ReadRouter {

    public record Read<T>(T value, String from) {
    }

    private static final Logger log = LoggerFactory.getLogger(ReadRouter.class);
    private static final Pattern LSN = Pattern.compile("[0-9A-F]{1,8}/[0-9A-F]{1,8}");

    private final JdbcClient primary;
    private final ReplicaDb replica;

    public ReadRouter(JdbcClient primary, ReplicaDb replica) {
        this.primary = primary;
        this.replica = replica;
    }

    public String currentLsn() {
        return primary.sql("SELECT pg_current_wal_lsn()::text").query(String.class).single();
    }

    public Read<Optional<Payment>> payment(UUID id, long merchantId, String minLsn) {
        return read(minLsn, db -> PaymentStore.find(db, id, merchantId));
    }

    public Read<Long> balance(long merchantId, String minLsn) {
        // La cuenta del comercio es un pasivo (crédito negativo): lo que le debemos es la suma con signo cambiado.
        return read(minLsn, db -> db.sql("""
                SELECT coalesce(-sum(amount), 0)::bigint FROM ledger_entries WHERE account_id = :account""")
                .param("account", "merchant:" + merchantId).query(Long.class).single());
    }

    private <T> Read<T> read(String minLsn, Function<JdbcClient, T> query) {
        if (replica.separate()) {
            try {
                if (minLsn == null || caughtUp(minLsn)) {
                    return new Read<>(query.apply(replica.jdbc()), "replica");
                }
            } catch (DataAccessException e) {
                log.warn("La réplica no responde, leo del primario: {}", e.getMessage());
            }
        }
        return new Read<>(query.apply(primary), "primary");
    }

    private boolean caughtUp(String minLsn) {
        if (!LSN.matcher(minLsn).matches()) {
            return false;       // un LSN raro no rompe nada: se lee del primario
        }
        return replica.jdbc().sql("""
                SELECT NOT pg_is_in_recovery()
                    OR coalesce(pg_last_wal_replay_lsn() >= CAST(:lsn AS pg_lsn), false)""")
                .param("lsn", minLsn).query(Boolean.class).single();
    }
}
