package lab.docs;

import java.time.Duration;

import org.springframework.boot.context.properties.ConfigurationProperties;

@ConfigurationProperties("docs")
public record DocsProps(String nodeId, String owner, Duration lease, Duration renewEvery, int snapshotEvery,
                        long maxLag, int maxLength, String snapshotDir, Duration pauseBeforeAppend, R2 r2) {

    public record R2(String accountId, String bucket, String accessKeyId, String secretAccessKey) {

        public boolean configured() {
            return !accountId.isBlank() && !bucket.isBlank() && !accessKeyId.isBlank() && !secretAccessKey.isBlank();
        }
    }
}
