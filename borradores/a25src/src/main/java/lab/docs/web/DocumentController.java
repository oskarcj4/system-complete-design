package lab.docs.web;

import java.util.List;
import java.util.Map;
import java.util.UUID;

import lab.docs.log.RevisionLog;
import lab.docs.session.Bus;
import lab.docs.session.Leases;
import lab.docs.snapshot.History;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

@RestController
@RequestMapping("/api/docs")
class DocumentController {

    record NewDoc(String title) {
    }

    private final Documents documents;
    private final History history;
    private final RevisionLog revisions;
    private final Leases leases;

    DocumentController(Documents documents, History history, RevisionLog revisions, Leases leases) {
        this.documents = documents;
        this.history = history;
        this.revisions = revisions;
        this.leases = leases;
    }

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    Map<String, Object> create(@RequestBody NewDoc body) {
        String title = body.title() == null || body.title().isBlank() ? "Sin título" : body.title().strip();
        if (title.length() > 200) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "título demasiado largo");
        }
        return Map.of("id", documents.create(title));
    }

    @GetMapping
    List<Documents.Doc> list() {
        return documents.list();
    }

    /** Se arma siempre desde el último snapshot y el log, no desde la memoria del dueño. */
    @GetMapping("/{id}")
    Map<String, Object> read(@PathVariable UUID id) {
        require(id);
        History.State state = history.load(id);
        String owner = leases.ownerOf(id);
        return Map.of("id", id, "rev", state.rev(), "text", state.text(), "owner", owner == null ? "" : owner);
    }

    @GetMapping("/{id}/revisions")
    List<Map<String, Object>> revisions(@PathVariable UUID id, @RequestParam(defaultValue = "0") long after) {
        require(id);
        return revisions.after(id, after).stream().map(Bus::message).toList();
    }

    private void require(UUID id) {
        if (!documents.exists(id)) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND);
        }
    }
}
