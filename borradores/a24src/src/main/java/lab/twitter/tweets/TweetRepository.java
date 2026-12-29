package lab.twitter.tweets;

import java.sql.ResultSet;
import java.sql.SQLException;
import java.util.List;
import java.util.Optional;

import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Repository;

@Repository
public class TweetRepository {

    private static final String COLUMNS = """
            t.id, t.author_id, t.body, coalesce(c.likes, 0) AS likes
            FROM tweets t LEFT JOIN tweet_counts c ON c.tweet_id = t.id""";

    private final JdbcClient jdbc;

    public TweetRepository(JdbcClient jdbc) {
        this.jdbc = jdbc;
    }

    public void insert(long id, long authorId, String body) {
        jdbc.sql("INSERT INTO tweets (id, author_id, body) VALUES (?, ?, ?)")
                .params(id, authorId, body).update();
    }

    public Optional<Tweet> find(long id) {
        return jdbc.sql("SELECT " + COLUMNS + " WHERE t.id = ? AND t.deleted_at IS NULL")
                .param(id).query(TweetRepository::map).optional();
    }

    /** Marca el borrado. Las copias en las timelines no se persiguen: la lectura las descarta. */
    public boolean delete(long id, long authorId) {
        return jdbc.sql("UPDATE tweets SET deleted_at = now() WHERE id = ? AND author_id = ? AND deleted_at IS NULL")
                .params(id, authorId).update() == 1;
    }

    /**
     * Hidratar en una sola consulta. De paso filtra: lo borrado no vuelve, y tampoco lo de una cuenta
     * que esta persona dejó de seguir, aunque su id siga en la timeline.
     */
    public List<Tweet> visible(long me, List<Long> ids) {
        if (ids.isEmpty()) {
            return List.of();
        }
        return jdbc.sql("SELECT " + COLUMNS + """
                 WHERE t.id IN (:ids) AND t.deleted_at IS NULL
                   AND (t.author_id = :me OR EXISTS (SELECT 1 FROM follows f
                        WHERE f.follower_id = :me AND f.followee_id = t.author_id))
                ORDER BY t.id DESC""")
                .param("ids", ids).param("me", me)
                .query(TweetRepository::map).list();
    }

    /** El fan-out en lectura de las cuentas famosas: hasta limit tweets de cada una, y de ahí los más nuevos. */
    public List<Tweet> fromCelebrities(long me, long before, int limit) {
        return jdbc.sql("""
                SELECT t.id, t.author_id, t.body, coalesce(c.likes, 0) AS likes
                FROM follows f
                JOIN users u ON u.id = f.followee_id AND u.celebrity
                CROSS JOIN LATERAL (SELECT id, author_id, body FROM tweets
                                    WHERE author_id = u.id AND id < :before AND deleted_at IS NULL
                                    ORDER BY id DESC LIMIT :limit) t
                LEFT JOIN tweet_counts c ON c.tweet_id = t.id
                WHERE f.follower_id = :me
                ORDER BY t.id DESC LIMIT :limit""")
                .param("me", me).param("before", before).param("limit", limit)
                .query(TweetRepository::map).list();
    }

    /** Con qué se reconstruye una timeline: lo propio y lo de las cuentas comunes que sigue. */
    public List<Long> recentForTimeline(long me, int limit) {
        return jdbc.sql("""
                SELECT id FROM tweets
                WHERE deleted_at IS NULL AND (author_id = :me OR author_id IN (
                      SELECT u.id FROM follows f JOIN users u ON u.id = f.followee_id
                      WHERE f.follower_id = :me AND NOT u.celebrity))
                ORDER BY id DESC LIMIT :limit""")
                .param("me", me).param("limit", limit)
                .query(Long.class).list();
    }

    public List<Long> recentBy(long authorId, int limit) {
        return jdbc.sql("SELECT id FROM tweets WHERE author_id = ? AND deleted_at IS NULL ORDER BY id DESC LIMIT ?")
                .params(authorId, limit).query(Long.class).list();
    }

    private static Tweet map(ResultSet rs, int row) throws SQLException {
        return new Tweet(Long.toString(rs.getLong("id")), Long.toString(rs.getLong("author_id")),
                rs.getString("body"), rs.getLong("likes"));
    }
}
