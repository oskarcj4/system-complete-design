package lab.pasarela.webhook;

import java.nio.charset.StandardCharsets;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.context.annotation.Profile;
import org.springframework.http.ResponseEntity;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RestController;

import com.stripe.exception.SignatureVerificationException;
import com.stripe.net.Webhook;

import lab.pasarela.PasarelaProps;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.json.JsonMapper;

/** Los avisos de Stripe: verificar, guardar y responder. El trabajo lo hace el worker. */
@RestController
@Profile("api")
public class StripeWebhookController {

    private static final Logger log = LoggerFactory.getLogger(StripeWebhookController.class);

    private final JdbcClient jdbc;
    private final JsonMapper json;
    private final PasarelaProps props;

    public StripeWebhookController(JdbcClient jdbc, JsonMapper json, PasarelaProps props) {
        this.jdbc = jdbc;
        this.json = json;
        this.props = props;
        if (props.stripe().webhookSecret() == null || !props.stripe().webhookSecret().startsWith("whsec_")) {
            throw new IllegalStateException("Falta STRIPE_WEBHOOK_SECRET (whsec_…): revisa tu .env");
        }
    }

    /** byte[]: la firma se calcula sobre los bytes exactos que mandó Stripe. */
    @PostMapping("/webhooks/stripe")
    ResponseEntity<Void> receive(@RequestBody byte[] body,
                                 @RequestHeader(name = "Stripe-Signature", required = false) String signature) {
        String payload = new String(body, StandardCharsets.UTF_8);
        if (signature == null) {
            return ResponseEntity.badRequest().build();
        }
        try {
            Webhook.Signature.verifyHeader(payload, signature, props.stripe().webhookSecret(),
                    props.stripe().tolerance());
        } catch (SignatureVerificationException e) {
            log.warn("Firma de webhook inválida: {}", e.getMessage());
            return ResponseEntity.badRequest().build();
        }
        JsonNode event = json.readTree(payload);
        String id = event.path("id").asString("");
        String type = event.path("type").asString("");
        JsonNode object = event.path("data").path("object");
        // En charge.refunded el objeto es el cargo: lo que nos interesa es su PaymentIntent.
        String intent = "payment_intent".equals(object.path("object").asString(""))
                ? object.path("id").asString("")
                : object.path("payment_intent").asString("");
        if (event.path("livemode").asBoolean(false) || id.isEmpty() || !intent.startsWith("pi_")) {
            log.warn("Evento {} {} ignorado", id, type);
            return ResponseEntity.ok().build();
        }
        jdbc.sql("INSERT INTO provider_events (event_id, type, object_id) VALUES (:id, :type, :obj) "
                        + "ON CONFLICT DO NOTHING")
                .param("id", id).param("type", type).param("obj", intent).update();
        return ResponseEntity.ok().build();
    }
}
