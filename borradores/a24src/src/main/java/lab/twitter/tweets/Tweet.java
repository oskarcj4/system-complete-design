package lab.twitter.tweets;

/** Los ids viajan como texto: un número de JavaScript pierde precisión por encima de 2^53. */
public record Tweet(String id, String authorId, String body, long likes) {
}
