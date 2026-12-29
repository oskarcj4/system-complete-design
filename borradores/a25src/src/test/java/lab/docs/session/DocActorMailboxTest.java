package lab.docs.session;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.UUID;

import org.junit.jupiter.api.Test;

/** El buzón solo, sin hilo, base ni Redis. */
class DocActorMailboxTest {

    private final UUID doc = UUID.randomUUID();
    private final DocActor actor = new DocActor(doc, null, () -> { });

    private OpRequest request(long seq) {
        return new OpRequest(doc, "ana", "ana", seq, 0, null);
    }

    @Test
    void lleno_rechazaSinBloquear() {
        for (int i = 0; i < DocActor.MAILBOX; i++) {
            assertThat(actor.offer(request(i))).isEqualTo(DocActor.Offer.QUEUED);
        }
        assertThat(actor.offer(request(-1))).isEqualTo(DocActor.Offer.FULL);
    }

    @Test
    void cerrado_avisaParaQueElCambioVuelvaAEntrar() {
        actor.close();

        assertThat(actor.offer(request(1))).isEqualTo(DocActor.Offer.CLOSED);
    }
}
