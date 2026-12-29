package lab.encargos;

import java.util.Map;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class VersionController {

    private final Map<String, String> version;

    public VersionController(@Value("${app.version.commit}") String commit,
                             @Value("${HOSTNAME:local}") String pod) {
        this.version = Map.of("commit", commit, "pod", pod);
    }

    @GetMapping("/api/version")
    public Map<String, String> version() {
        return version;
    }
}
