package lab.twitter.fanout;

/** Reparte un tweet entre las timelines de los seguidores. Cuando vuelve sin excepción, terminó. */
public interface Fanout {

    void fanOut(long tweetId, long authorId);
}
