package lab.docs.web;

import java.util.List;
import java.util.UUID;

import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Repository;

@Repository
public class Documents {

    public record Doc(UUID id, String title, long epoch, long rev) {
    }

    private final JdbcClient db;

    public Documents(JdbcClient db) {
        this.db = db;
    }

    public UUID create(String title) {
        UUID id = UUID.randomUUID();
        db.sql("INSERT INTO documents (id, title) VALUES (?, ?)").params(id, title).update();
        return id;
    }

    public boolean exists(UUID id) {
        return db.sql("SELECT count(*) FROM documents WHERE id = ?").param(id).query(Integer.class).single() == 1;
    }

    public List<Doc> list() {
        return db.sql("SELECT id, title, epoch, head_rev FROM documents ORDER BY created_at DESC LIMIT 50")
                .query((rs, i) -> new Doc(rs.getObject("id", UUID.class), rs.getString("title"),
                        rs.getLong("epoch"), rs.getLong("head_rev")))
                .list();
    }
}
