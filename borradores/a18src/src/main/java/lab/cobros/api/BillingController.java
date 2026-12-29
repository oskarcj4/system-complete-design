package lab.cobros.api;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import org.springframework.context.annotation.Profile;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

import lab.cobros.Event;
import lab.cobros.EventCodec;
import lab.cobros.Publisher;
import lab.cobros.Topics;

@RestController
@Profile("api")
public class BillingController {

    record Run(String periodo) {
    }

    record Price(int precio) {
    }

    record Fault(String tipo, int veces) {
    }

    record Poison(String cliente) {
    }

    private final JdbcClient jdbc;
    private final EventIssuer issuer;
    private final EventCodec codec;
    private final Publisher publisher;
    private final DlqService dlq;

    public BillingController(JdbcClient jdbc, EventIssuer issuer, EventCodec codec, Publisher publisher,
                             DlqService dlq) {
        this.jdbc = jdbc;
        this.issuer = issuer;
        this.codec = codec;
        this.publisher = publisher;
        this.dlq = dlq;
    }

    /** Un cobro por cliente. Repetirlo publica los mismos eventos otra vez: para Kafka son mensajes nuevos. */
    @PostMapping("/api/cobros")
    @ResponseStatus(HttpStatus.ACCEPTED)
    Map<String, Object> run(@RequestBody Run run) {
        if (run.periodo() == null || !run.periodo().matches("\\d{4}-(0[1-9]|1[0-2])")) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "periodo: AAAA-MM");
        }
        List<String> customers = jdbc.sql("SELECT id FROM customers ORDER BY id").query(String.class).list();
        for (String customer : customers) {
            publish(issuer.chargeDue(customer, run.periodo()));
        }
        return Map.of("publicados", customers.size());
    }

    @PutMapping("/api/clientes/{id}/precio")
    @ResponseStatus(HttpStatus.ACCEPTED)
    Event price(@PathVariable String id, @RequestBody Price price) {
        if (price.precio() <= 0) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "precio: centavos, mayor que cero");
        }
        Event event = issuer.priceChanged(id, price.precio());
        publish(event);
        return event;
    }

    @PostMapping("/api/clientes/{id}/fallas")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    void fault(@PathVariable String id, @RequestBody Fault fault) {
        if (!Event.CHARGE_DUE.equals(fault.tipo()) && !Event.PRICE_CHANGED.equals(fault.tipo())) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "tipo desconocido");
        }
        jdbc.sql("""
                INSERT INTO faults (customer_id, event_type, remaining) VALUES (:id, :type, :times)
                ON CONFLICT (customer_id, event_type) DO UPDATE SET remaining = :times""")
                .param("id", id).param("type", fault.tipo()).param("times", fault.veces()).update();
    }

    @PostMapping("/api/veneno")
    @ResponseStatus(HttpStatus.ACCEPTED)
    void poison(@RequestBody Poison poison) {
        publisher.send(Topics.CHARGES, poison.cliente(), "{esto no es json");
    }

    @GetMapping("/api/clientes/{id}")
    Map<String, Object> customer(@PathVariable String id) {
        Map<String, Object> body = new LinkedHashMap<>(jdbc.sql("""
                SELECT id, price_cents, issued_version, applied_version FROM customers WHERE id = :id""")
                .param("id", id).query().listOfRows().stream().findFirst()
                .orElseThrow(() -> new UnknownCustomerException(id)));
        body.put("cobros", jdbc.sql("""
                SELECT period, amount_cents, version, worker FROM charges
                WHERE customer_id = :id ORDER BY id""").param("id", id).query().listOfRows());
        return body;
    }

    @GetMapping("/api/informe")
    Map<String, Object> report() {
        Map<String, Object> body = new LinkedHashMap<>(jdbc.sql("""
                SELECT count(*) AS cobros,
                       count(DISTINCT (customer_id, period)) AS distintos,
                       count(*) - count(DISTINCT (customer_id, period)) AS duplicados,
                       coalesce(sum(amount_cents), 0) AS centavos
                FROM charges""").query().singleRow());
        body.put("reportes", jdbc.sql("SELECT period, events FROM period_totals ORDER BY period")
                .query().listOfRows());
        return body;
    }

    @GetMapping("/api/dlq")
    List<Map<String, Object>> deadLetters() {
        return dlq.pending();
    }

    @PostMapping("/api/dlq/reinyectar")
    Map<String, Object> replay() {
        return Map.of("reinyectados", dlq.replay());
    }

    private void publish(Event event) {
        publisher.send(Topics.CHARGES, event.customerId(), codec.write(event));
    }
}
