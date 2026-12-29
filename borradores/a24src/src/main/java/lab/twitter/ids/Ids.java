package lab.twitter.ids;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

import lab.twitter.AppProps;

/** El generador de este proceso: alquila un id de worker al arrancar y lo renueva mientras vive. */
@Component
public class Ids {

    private static final Logger log = LoggerFactory.getLogger(Ids.class);

    private final WorkerIdLease leases;
    private final int workerId;
    private final IdGenerator generator;
    private final long leaseNanos;
    private volatile long validUntil;

    public Ids(WorkerIdLease leases, LabClock clock, IdGeneratorFactory factory, AppProps props) {
        this.leases = leases;
        this.leaseNanos = props.snowflake().lease().toNanos();
        this.validUntil = System.nanoTime() + leaseNanos;
        WorkerIdLease.Lease lease = leases.acquire();
        this.workerId = lease.workerId();
        this.generator = factory.create(workerId, clock::millis, props.snowflake().maxBackwardsMs(), lease.lastMs());
        log.info("Genero ids como worker {}", workerId);
    }

    public long next() {
        // Sin renovar a tiempo, otro proceso puede tener ya este id: mejor fallar que repetir.
        if (System.nanoTime() > validUntil) {
            throw new IllegalStateException("venció el lease del id de worker " + workerId);
        }
        return generator.next();
    }

    @Scheduled(fixedDelayString = "${app.snowflake.renew-every-ms}")
    void renew() {
        long start = System.nanoTime();
        if (leases.renew(workerId, generator.lastMs())) {
            validUntil = start + leaseNanos;
        } else {
            validUntil = start - 1;
            log.error("Perdí el id de worker {}", workerId);
        }
    }

    public int workerId() {
        return workerId;
    }
}
