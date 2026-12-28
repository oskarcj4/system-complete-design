package lab.docs.session;

import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

import lab.docs.DocsProps;
import lab.docs.log.RevisionLog;
import lab.docs.snapshot.History;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Component;

/** El dueño, versión con hilos: cada documento tiene un actor con su buzón. */
@Component
@ConditionalOnProperty(name = "docs.owner", havingValue = "actor")
public class ActorOwners implements Owners, AutoCloseable {

    private static final Logger log = LoggerFactory.getLogger(ActorOwners.class);

    private final ConcurrentHashMap<UUID, DocActor> actors = new ConcurrentHashMap<>();
    private final ExecutorService threads = Executors.newVirtualThreadPerTaskExecutor();
    private final DocActor.Env env;
    private final Bus bus;
    private final String nodeId;

    public ActorOwners(Processor processor, RevisionLog revisions, History history, Bus bus, DocsProps props) {
        this.bus = bus;
        this.nodeId = props.nodeId();
        this.env = new DocActor.Env(processor, revisions, history, bus, nodeId, threads);
    }

    @Override
    public void submit(OpRequest r) {
        // computeIfAbsent es atómico: aunque lleguen mil hilos a la vez, nace un solo actor por documento.
        DocActor actor = actors.computeIfAbsent(r.doc(), this::start);
        switch (actor.offer(r)) {
            case QUEUED -> {
            }
            case FULL -> log.warn("buzón lleno en {}: se descarta el envío {} de {}", r.doc(), r.seq(), r.clientId());
            case CLOSED -> bus.toNode(nodeId, r);
        }
    }

    private DocActor start(UUID doc) {
        DocActor[] self = new DocActor[1];
        self[0] = new DocActor(doc, env, () -> actors.remove(doc, self[0]));
        threads.execute(self[0]);
        return self[0];
    }

    @Override
    public void forget(UUID doc) {
        DocActor actor = actors.remove(doc);
        if (actor != null) {
            actor.close();
        }
    }

    @Override
    public Set<UUID> held() {
        return Set.copyOf(actors.keySet());
    }

    @Override
    public void close() {
        actors.values().forEach(DocActor::close);
        threads.close();
    }
}
