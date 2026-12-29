package lab.pedidos.catalog;

import java.util.List;
import java.util.Locale;
import java.util.UUID;

import org.springframework.context.annotation.Profile;
import org.springframework.dao.DataAccessException;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Service;

import tools.jackson.core.type.TypeReference;
import tools.jackson.databind.json.JsonMapper;

import lab.pedidos.AppProps;
import lab.pedidos.web.ApiError;

/** Catálogo con cache-aside (M04). La clave lleva la versión del menú: cambiar el menú es subir el número. */
@Service
@Profile("api")
public class CatalogService {

    static final String VERSION_KEY = "menu:version";

    private final JdbcClient jdbc;
    private final StringRedisTemplate redis;
    private final JsonMapper json;
    private final AppProps props;

    public CatalogService(JdbcClient jdbc, StringRedisTemplate redis, JsonMapper json, AppProps props) {
        this.jdbc = jdbc;
        this.redis = redis;
        this.json = json;
        this.props = props;
    }

    public List<Dish> search(String query) {
        String q = query == null ? "" : query.strip().toLowerCase(Locale.ROOT);
        if (q.length() > 50) {
            throw ApiError.badRequest("La búsqueda admite hasta 50 caracteres");
        }
        String key = null;
        try {
            // La versión se lee ANTES de consultar. Si el menú cambia en medio, lo que se guarde queda
            // bajo la versión vieja, que ya nadie lee.
            String version = redis.opsForValue().get(VERSION_KEY);
            key = "menu:" + (version == null ? "0" : version) + ":" + q;
            String hit = redis.opsForValue().get(key);
            if (hit != null) {
                return json.readValue(hit, new TypeReference<List<Dish>>() {
                });
            }
        } catch (DataAccessException redisDown) {
            key = null;
        }
        List<Dish> dishes = query(q);
        if (key != null) {
            try {
                redis.opsForValue().set(key, json.writeValueAsString(dishes), props.catalog().cacheTtl());
            } catch (DataAccessException redisDown) {
                // Sin Redis el catálogo sale de la base: más lento, pero sale.
            }
        }
        return dishes;
    }

    private List<Dish> query(String q) {
        // % y _ son comodines de LIKE: se escapan para que la persona busque esos caracteres tal cual.
        String like = "%" + q.replace("!", "!!").replace("%", "!%").replace("_", "!_") + "%";
        return jdbc.sql("""
                SELECT id, name, description, price_cents, available, photo_key FROM dishes
                WHERE available AND name ILIKE :like ESCAPE '!'
                ORDER BY name LIMIT 50
                """).param("like", like).query(Dish.class).list();
    }

    public void update(long id, Integer priceCents, Boolean available) {
        if (priceCents != null && priceCents <= 0) {
            throw ApiError.badRequest("El precio tiene que ser mayor que cero");
        }
        int rows = jdbc.sql("""
                UPDATE dishes SET price_cents = coalesce(:price, price_cents),
                                  available = coalesce(:available, available)
                WHERE id = :id
                """).param("price", priceCents).param("available", available).param("id", id).update();
        if (rows == 0) {
            throw ApiError.notFound("El plato");
        }
        invalidate();
    }

    /** Devuelve la clave nueva de la foto. Cambiar de foto es cambiar de clave: nunca se sirve la vieja. */
    public String newPhotoKey(long id) {
        String key = "dish-" + id + "-" + UUID.randomUUID().toString().substring(0, 8) + ".jpg";
        int rows = jdbc.sql("UPDATE dishes SET photo_key = :key WHERE id = :id")
                .param("key", key).param("id", id).update();
        if (rows == 0) {
            throw ApiError.notFound("El plato");
        }
        invalidate();
        return key;
    }

    private void invalidate() {
        try {
            redis.opsForValue().increment(VERSION_KEY);
        } catch (DataAccessException redisDown) {
            // Si no se pudo invalidar, el TTL pone el tope a cuánto se ve el dato viejo.
        }
    }
}
