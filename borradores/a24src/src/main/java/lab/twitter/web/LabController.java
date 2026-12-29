package lab.twitter.web;

import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import lab.twitter.ids.LabClock;

/** Solo con app.lab=true: mueve el reloj del generador, no el de la máquina. */
@RestController
@ConditionalOnProperty(name = "app.lab", havingValue = "true")
public class LabController {

    private final LabClock clock;

    public LabController(LabClock clock) {
        this.clock = clock;
    }

    @PostMapping("/lab/clock")
    public String offset(@RequestParam long offsetMs) {
        clock.offset(offsetMs);
        return "reloj del generador: " + offsetMs + " ms";
    }
}
