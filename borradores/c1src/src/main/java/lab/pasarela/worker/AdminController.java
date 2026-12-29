package lab.pasarela.worker;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.time.LocalDate;

import org.springframework.context.annotation.Profile;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import lab.pasarela.PasarelaProps;

/** Conciliar a mano. Vive en el worker, que solo escucha en tu máquina. */
@RestController
@Profile("worker")
public class AdminController {

    private final Reconciler reconciler;
    private final PasarelaProps props;

    public AdminController(Reconciler reconciler, PasarelaProps props) {
        this.reconciler = reconciler;
        this.props = props;
    }

    @PostMapping("/admin/conciliacion")
    ResponseEntity<Object> reconcile(@RequestHeader("Admin-Token") String token, @RequestParam LocalDate day) {
        String expected = props.adminToken();
        if (expected == null || expected.isBlank() || !MessageDigest.isEqual(
                expected.getBytes(StandardCharsets.UTF_8), token.getBytes(StandardCharsets.UTF_8))) {
            return ResponseEntity.status(401).build();
        }
        return reconciler.run(day)
                .<ResponseEntity<Object>>map(ResponseEntity::ok)
                .orElseGet(() -> ResponseEntity.status(409).body("Ya hay una corrida abierta para " + day));
    }
}
