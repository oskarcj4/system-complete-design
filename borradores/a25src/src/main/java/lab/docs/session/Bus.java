package lab.docs.session;

import java.util.LinkedHashMap;
import java.util.Map;
import java.util.UUID;

import lab.docs.log.Revision;
import lab.docs.ot.OpJson;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.stereotype.Component;
import tools.jackson.databind.json.JsonMapper;

/**
 * Redis Pub/Sub. doc:{id} lleva lo que ven las pestañas de un documento y node:{id} los cambios que le tocan
 * a un proceso. Pub/Sub no guarda nada: lo que se pierde lo recuperan el reenvío del cliente y el log.
 */
@Component
public class Bus {

    private final StringRedisTemplate redis;
    private final JsonMapper json;

    public Bus(StringRedisTemplate redis, JsonMapper json) {
        this.redis = redis;
        this.json = json;
    }

    public void toDoc(UUID doc, Map<String, Object> message) {
        redis.convertAndSend("doc:" + doc, json.writeValueAsString(message));
    }

    public void toNode(String node, OpRequest request) {
        redis.convertAndSend("node:" + node, json.writeValueAsString(request));
    }

    public void revision(UUID doc, Revision r) {
        toDoc(doc, message(r));
    }

    /** Un aviso para una sola pestaña. */
    public void reject(OpRequest request, String type, String reason) {
        toDoc(request.doc(), Map.of("type", type, "to", request.clientId(), "reason", reason));
    }

    public static Map<String, Object> message(Revision r) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("type", "op");
        m.put("rev", r.rev());
        m.put("op", OpJson.write(r.op()));
        m.put("client", r.clientId());
        m.put("seq", r.seq());
        m.put("user", r.user());
        return m;
    }
}
