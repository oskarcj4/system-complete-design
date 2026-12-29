package lab.pasarela.tienda;

import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.util.Optional;
import java.util.UUID;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.context.annotation.Profile;
import org.springframework.http.ResponseEntity;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RestController;

import lab.pasarela.PasarelaProps;
import lab.pasarela.signing.WebhookSignature;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.json.JsonMapper;

/**
 * El otro lado: lo que escribe un comercio que usa la pasarela. Verifica la firma antes de leer nada y deduplica
 * por el id del evento, porque el mismo aviso puede llegar dos veces.
 */
@RestController
@Profile("tienda")
public class ReceiverController {

    private static final Logger log = LoggerFactory.getLogger(ReceiverController.class);

    private final JdbcClient jdbc;
    private final JsonMapper json;
    private final PasarelaProps props;

    public ReceiverController(JdbcClient jdbc, JsonMapper json, PasarelaProps props) {
        this.jdbc = jdbc;
        this.json = json;
        this.props = props;
    }

    @PostMapping("/webhooks/pasarela/{merchantId}")
    ResponseEntity<Void> receive(@PathVariable long merchantId, @RequestBody byte[] body,
                                 @RequestHeader(name = "Pasarela-Signature", required = false) String signature) {
        String payload = new String(body, StandardCharsets.UTF_8);
        // Una tienda real tiene su secreto en una variable de entorno; esta atiende a las dos y lo lee de la base.
        Optional<String> secret = jdbc.sql("SELECT webhook_secret FROM merchants WHERE id = :id")
                .param("id", merchantId).query(String.class).optional();
        if (secret.isEmpty() || !WebhookSignature.verify(secret.get(), signature, payload,
                Instant.now().getEpochSecond(), 300)) {
            log.warn("Aviso con firma inválida: rechazado");
            return ResponseEntity.status(401).build();
        }
        if (props.tienda().fail()) {
            return ResponseEntity.status(500).build();      // el interruptor para ver los reintentos
        }
        JsonNode event = json.readTree(payload);
        int inserted = jdbc.sql("""
                INSERT INTO shop_inbox (event_id, type, payment_id) VALUES (:id, :type, :payment)
                ON CONFLICT DO NOTHING""")
                .param("id", UUID.fromString(event.path("id").stringValue()))
                .param("type", event.path("type").stringValue())
                .param("payment", UUID.fromString(event.path("payment").path("id").stringValue()))
                .update();
        // Aquí iría el efecto (marcar el pedido como pagado), en la misma transacción que este INSERT.
        log.info("Aviso {} {}", event.path("type").stringValue(), inserted == 1 ? "nuevo" : "repetido");
        return ResponseEntity.ok().build();
    }
}
