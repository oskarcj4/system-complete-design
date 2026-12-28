package lab.docs.session;

import java.util.UUID;
import java.util.concurrent.locks.ReentrantLock;
import java.util.stream.Stream;

import lab.docs.DocsProps;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.context.event.ContextClosedEvent;
import org.springframework.context.event.EventListener;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

/** Cualquier réplica recibe un cambio; lo procesa la que tiene el lease del documento. */
@Component
public class Router {

    private static final Logger log = LoggerFactory.getLogger(Router.class);

    private final Leases leases;
    private final Owners owners;
    private final Bus bus;
    private final String nodeId;
    private final ReentrantLock[] locks = Stream.generate(ReentrantLock::new).limit(64).toArray(ReentrantLock[]::new);

    public Router(Leases leases, Owners owners, Bus bus, DocsProps props) {
        this.leases = leases;
        this.owners = owners;
        this.bus = bus;
        this.nodeId = props.nodeId();
    }

    public void route(OpRequest r) {
        String owner = owner(r.doc());
        if (nodeId.equals(owner)) {
            owners.submit(r);
        } else if (owner != null) {
            bus.toNode(owner, r);                // si no hay nadie escuchando, el cliente reenvía
        }
    }

    /**
     * Quién atiende el documento, tomándolo si está libre. Va con candado por tramo: sin él, otro hilo ve el
     * lease nuevo antes del forget, abre el documento y se lo borran a mitad de camino.
     */
    private String owner(UUID doc) {
        ReentrantLock lock = locks[Math.floorMod(doc.hashCode(), locks.length)];
        lock.lock();
        try {
            String owner = leases.ownerOf(doc);
            if (owner != null) {
                return owner;
            }
            if (leases.tryAcquire(doc)) {
                owners.forget(doc);              // lo que hubiera en memoria es de un lease anterior
                return nodeId;
            }
            return leases.ownerOf(doc);
        } finally {
            lock.unlock();
        }
    }

    @Scheduled(fixedDelayString = "${docs.renew-every:3s}")
    void renew() {
        for (UUID doc : owners.held()) {
            if (!leases.renew(doc)) {
                log.warn("lease perdido: {}", doc);
                owners.forget(doc);
            }
        }
    }

    /** Al apagarse, suelta sus documentos para que otra réplica no espere a que venzan. */
    @EventListener(ContextClosedEvent.class)   // antes de que se cierre la conexión con Redis
    void release() {
        owners.held().forEach(leases::release);
    }
}
