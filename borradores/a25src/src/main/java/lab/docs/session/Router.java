package lab.docs.session;

import java.util.UUID;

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

    public Router(Leases leases, Owners owners, Bus bus, DocsProps props) {
        this.leases = leases;
        this.owners = owners;
        this.bus = bus;
        this.nodeId = props.nodeId();
    }

    public void route(OpRequest r) {
        String owner = leases.ownerOf(r.doc());
        if (owner == null) {
            if (leases.tryAcquire(r.doc())) {
                owners.forget(r.doc());          // lo que hubiera en memoria es de un lease anterior
                owner = nodeId;
            } else {
                owner = leases.ownerOf(r.doc());
            }
        }
        if (nodeId.equals(owner)) {
            owners.submit(r);
        } else if (owner != null) {
            bus.toNode(owner, r);                // si no hay nadie escuchando, el cliente reenvía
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
