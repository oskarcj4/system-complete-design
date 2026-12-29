package lab.docs.session;

import static org.assertj.core.api.Assertions.assertThat;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.CyclicBarrier;
import java.util.concurrent.Executors;
import java.util.stream.LongStream;

import lab.docs.TestcontainersConfig;
import lab.docs.log.Revision;
import lab.docs.log.RevisionLog;
import lab.docs.snapshot.History;
import lab.docs.web.Documents;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.Timeout;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.context.annotation.Import;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import tools.jackson.databind.json.JsonMapper;

/** Las mismas pruebas corren contra las dos versiones del dueño. Necesitan Docker. */
@SpringBootTest
@Import(TestcontainersConfig.class)
abstract class OwnersTestBase {

    private static final Path SNAPSHOTS = temp();

    private static Path temp() {
        try {
            return Files.createTempDirectory("snapshots");
        } catch (IOException e) {
            throw new IllegalStateException(e);
        }
    }

    @DynamicPropertySource
    static void properties(DynamicPropertyRegistry registry) {
        registry.add("docs.snapshot-dir", SNAPSHOTS::toString);
        registry.add("docs.node-id", () -> "prueba");
    }

    @Autowired Router router;
    @Autowired RevisionLog revisions;
    @Autowired History history;
    @Autowired Documents documents;
    @Autowired JsonMapper json;

    private OpRequest insert(UUID doc, String client, long seq, long base, String text) {
        return new OpRequest(doc, client, client, seq, base, json.readTree(json.writeValueAsString(List.of(text))));
    }

    private List<Revision> await(UUID doc, int count) throws InterruptedException {
        List<Revision> log = revisions.after(doc, 0);
        for (int i = 0; i < 200 && log.size() < count; i++) {
            Thread.sleep(50);
            log = revisions.after(doc, 0);
        }
        assertThat(log).hasSize(count);
        return log;
    }

    @Test
    void unReenvioNoSeGuardaDosVeces() throws Exception {
        UUID doc = documents.create("reenvío");
        OpRequest request = insert(doc, "ana", 1, 0, "hola");

        router.route(request);
        router.route(request);
        router.route(insert(doc, "ana", 2, 1, "!"));

        await(doc, 2);
        assertThat(history.load(doc).text()).isEqualTo("!hola");
    }

    @Test
    void unClienteAtrasadoSeTransforma() throws Exception {
        UUID doc = documents.create("atrasado");
        for (int i = 1; i <= 3; i++) {
            router.route(insert(doc, "ana", i, i - 1, "a" + i + " "));
        }
        await(doc, 3);

        router.route(insert(doc, "beto", 1, 0, "beto "));

        await(doc, 4);
        assertThat(history.load(doc).text()).isEqualTo("a3 a2 a1 beto ");
    }

    @Test
    void unaEpocaViejaNoEscribe() {
        UUID doc = documents.create("dos dueños");
        long first = revisions.claim(doc).orElseThrow().epoch();
        long second = revisions.claim(doc).orElseThrow().epoch();
        var op = lab.docs.ot.TextOp.builder().insert("x").build();
        var batch = List.of(new Revision(1, op, "ana", 1, "ana"));

        assertThat(revisions.append(doc, first, batch)).isFalse();
        assertThat(revisions.after(doc, 0)).isEmpty();
        assertThat(revisions.append(doc, second, batch)).isTrue();
    }

    @Test
    void sinSnapshotsElLogAlcanza() throws Exception {
        UUID doc = documents.create("snapshots");
        for (int i = 1; i <= 12; i++) {
            router.route(insert(doc, "ana", i, i - 1, i + " "));
        }
        await(doc, 12);
        String before = history.load(doc).text();
        Path folder = SNAPSHOTS.resolve("docs/" + doc + "/snap");
        for (int i = 0; i < 100 && !Files.exists(folder.resolve("000000000010.txt")); i++) {
            Thread.sleep(50);                       // con actores, el snapshot lo escribe otro hilo
        }

        try (var files = Files.list(folder)) {
            for (Path file : files.toList()) {
                Files.writeString(file, "basura");
            }
        }

        assertThat(history.load(doc).text()).isEqualTo(before);
    }

    @Test
    @Timeout(60)                                    // un deadlock no deja la prueba colgada
    void cincuentaPestanasALaVez() throws Exception {
        UUID doc = documents.create("carrera");
        int tabs = 50;
        var barrier = new CyclicBarrier(tabs);
        try (var threads = Executors.newVirtualThreadPerTaskExecutor()) {
            var futures = new ArrayList<java.util.concurrent.Future<?>>();
            for (int i = 0; i < tabs; i++) {
                String client = "c" + i;
                futures.add(threads.submit(() -> {
                    barrier.await();
                    router.route(insert(doc, client, 1, 0, "."));
                    return null;
                }));
            }
            for (var future : futures) {
                future.get();
            }
        }

        List<Revision> log = await(doc, tabs);
        assertThat(log).extracting(Revision::rev).containsExactlyElementsOf(LongStream.rangeClosed(1, tabs).boxed().toList());
        assertThat(history.load(doc).text()).hasSize(tabs);
        // Una sola época: nadie abrió una segunda sesión del mismo documento.
        assertThat(documents.list()).filteredOn(d -> d.id().equals(doc)).extracting(Documents.Doc::epoch)
                .containsExactly(1L);
    }
}
