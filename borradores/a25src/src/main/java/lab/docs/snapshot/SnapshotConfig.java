package lab.docs.snapshot;

import java.nio.file.Path;

import lab.docs.DocsProps;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

@Configuration
class SnapshotConfig {

    @Bean
    SnapshotStore snapshotStore(DocsProps props) {
        return props.r2().configured()
                ? new R2SnapshotStore(props.r2())
                : new DirSnapshotStore(Path.of(props.snapshotDir()));
    }
}
