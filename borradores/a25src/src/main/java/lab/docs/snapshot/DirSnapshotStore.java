package lab.docs.snapshot;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.NoSuchFileException;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.util.Optional;

public class DirSnapshotStore implements SnapshotStore {

    private final Path root;

    public DirSnapshotStore(Path root) {
        this.root = root;
    }

    @Override
    public void put(String key, byte[] bytes) {
        try {
            Path target = root.resolve(key);
            Files.createDirectories(target.getParent());
            // Se escribe aparte y se renombra: nadie lee medio snapshot.
            Path tmp = Files.createTempFile(target.getParent(), "snap", ".tmp");
            Files.write(tmp, bytes);
            Files.move(tmp, target, StandardCopyOption.ATOMIC_MOVE);
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }

    @Override
    public Optional<byte[]> get(String key) {
        try {
            return Optional.of(Files.readAllBytes(root.resolve(key)));
        } catch (NoSuchFileException e) {
            return Optional.empty();
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }
}
