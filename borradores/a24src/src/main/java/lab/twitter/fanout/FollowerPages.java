package lab.twitter.fanout;

import java.util.List;

import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Component;

import lab.twitter.AppProps;

/** Los seguidores de una cuenta, por páginas: cada página empieza donde terminó la anterior. */
@Component
public class FollowerPages {

    private final JdbcClient jdbc;
    private final int pageSize;

    public FollowerPages(JdbcClient jdbc, AppProps props) {
        this.jdbc = jdbc;
        this.pageSize = props.fanout().pageSize();
    }

    public boolean deleted(long tweetId) {
        return jdbc.sql("SELECT deleted_at IS NOT NULL FROM tweets WHERE id = ?").param(tweetId)
                .query(Boolean.class).optional().orElse(true);
    }

    public List<Long> after(long authorId, long lastFollowerId) {
        return jdbc.sql("""
                SELECT follower_id FROM follows
                WHERE followee_id = ? AND follower_id > ?
                ORDER BY follower_id LIMIT ?""")
                .params(authorId, lastFollowerId, pageSize)
                .query(Long.class).list();
    }
}
