package lab.cerca.drivers;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.dao.DataAccessException;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

/** La limpieza. La respuesta correcta no depende de él: nearby.lua ya filtra. */
@Component
class GhostSweeper {

    private static final Logger log = LoggerFactory.getLogger(GhostSweeper.class);

    private final LiveDrivers live;

    GhostSweeper(LiveDrivers live) {
        this.live = live;
    }

    @Scheduled(fixedDelayString = "${app.drivers.sweep-every}")
    void sweep() {
        try {
            long removed = live.sweep();
            if (removed > 0) {
                log.info("barridos {} repartidores sin señal", removed);
            }
        } catch (DataAccessException e) {
            log.warn("sin barrido: Redis no contesta ({})", e.getMessage());
        }
    }
}
