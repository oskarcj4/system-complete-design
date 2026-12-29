package lab.pedidos.catalog;

import java.util.List;
import java.util.Map;

import org.springframework.context.annotation.Profile;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import lab.pedidos.AppProps;
import lab.pedidos.files.SignedUrls;

@RestController
@Profile("api")
public class CatalogController {

    private final CatalogService catalog;
    private final SignedUrls urls;
    private final AppProps props;

    public CatalogController(CatalogService catalog, SignedUrls urls, AppProps props) {
        this.catalog = catalog;
        this.urls = urls;
        this.props = props;
    }

    record DishView(long id, String name, String description, int priceCents, String photoUrl) {
    }

    @GetMapping("/dishes")
    List<DishView> search(@RequestParam(required = false) String q) {
        // La URL se firma al responder, no al llenar la caché: así nunca sale una vencida.
        return catalog.search(q).stream()
                .map(d -> new DishView(d.id(), d.name(), d.description(), d.priceCents(),
                        d.photoKey() == null ? null : urls.url("GET", d.photoKey(), props.files().readTtl())))
                .toList();
    }

    record DishPatch(Integer priceCents, Boolean available) {
    }

    @PatchMapping("/dishes/admin/{id}")
    Map<String, Long> update(@PathVariable long id, @RequestBody DishPatch patch) {
        catalog.update(id, patch.priceCents(), patch.available());
        return Map.of("id", id);
    }

    @PostMapping("/dishes/admin/{id}/photo-url")
    Map<String, String> photoUrl(@PathVariable long id) {
        String key = catalog.newPhotoKey(id);
        return Map.of("uploadUrl", urls.url("PUT", key, props.files().uploadTtl()));
    }
}
