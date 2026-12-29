package lab.docs.session;

import java.util.ArrayList;
import java.util.List;

import lab.docs.DocsProps;
import lab.docs.log.Revision;
import lab.docs.log.RevisionLog;
import lab.docs.ot.OpJson;
import lab.docs.ot.TextOp;
import lab.docs.ot.Transform;
import org.springframework.stereotype.Component;

/** Qué hacer con un cambio. No escribe nada: decide con el estado que le pasan. */
@Component
public class Processor {

    public sealed interface Outcome {
    }

    /** Ya está en el log: se vuelve a avisar, no se vuelve a guardar. */
    public record Duplicate(Revision revision) implements Outcome {
    }

    public record Accepted(Revision revision, String text) implements Outcome {
    }

    public record Rejected(String type, String reason) implements Outcome {
    }

    private final RevisionLog log;
    private final DocsProps props;

    public Processor(RevisionLog log, DocsProps props) {
        this.log = log;
        this.props = props;
    }

    /**
     * @param head    la última revisión, contando las pendientes
     * @param text    el documento en head
     * @param pending revisiones ya aceptadas que todavía no están en el log (solo la versión con actores)
     */
    public Outcome process(OpRequest r, long head, String text, List<Revision> pending) {
        Revision seen = pending.stream()
                .filter(p -> p.clientId().equals(r.clientId()) && p.seq() == r.seq())
                .findFirst()
                .or(() -> log.find(r.doc(), r.clientId(), r.seq()))
                .orElse(null);
        if (seen != null) {
            return new Duplicate(seen);
        }
        if (r.base() < 0 || r.base() > head || head - r.base() > props.maxLag()) {
            return new Rejected("resync", "base " + r.base() + " fuera de rango; el documento va por " + head);
        }
        try {
            TextOp op = OpJson.read(r.op());
            // Contra todo lo que entró después de la revisión que el cliente conocía, en orden.
            List<Revision> missed = new ArrayList<>();
            if (r.base() < head) {
                missed.addAll(log.after(r.doc(), r.base()));
                pending.stream().filter(p -> p.rev() > r.base()).forEach(missed::add);
            }
            for (Revision prior : missed) {
                op = Transform.transform(op, prior.op(), false).a();
            }
            String next = op.apply(text);
            if (next.length() > props.maxLength()) {
                return new Rejected("error", "el documento no puede pasar de " + props.maxLength() + " caracteres");
            }
            return new Accepted(new Revision(head + 1, op, r.clientId(), r.seq(), r.user()), next);
        } catch (IllegalArgumentException e) {
            return new Rejected("error", e.getMessage());
        }
    }
}
