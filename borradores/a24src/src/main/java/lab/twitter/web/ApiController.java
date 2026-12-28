package lab.twitter.web;

import java.util.List;

import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import lab.twitter.counters.Likes;
import lab.twitter.follows.FollowService;
import lab.twitter.ids.Ids;
import lab.twitter.timeline.TimelineService;
import lab.twitter.tweets.Tweet;
import lab.twitter.tweets.TweetService;

/**
 * X-User dice quién llama. Es un atajo del laboratorio: cualquiera puede escribir cualquier número.
 * En un sistema real sale de una sesión o de un token que el servidor verifica.
 */
@RestController
public class ApiController {

    public record NewUser(@NotBlank @Size(max = 30) String handle) {
    }

    public record NewTweet(@NotBlank @Size(max = 280) String body) {
    }

    public record Page(List<Tweet> tweets, String next) {
    }

    private final TweetService tweets;
    private final FollowService follows;
    private final TimelineService timelines;
    private final Likes likes;
    private final Ids ids;

    public ApiController(TweetService tweets, FollowService follows, TimelineService timelines, Likes likes,
            Ids ids) {
        this.tweets = tweets;
        this.follows = follows;
        this.timelines = timelines;
        this.likes = likes;
        this.ids = ids;
    }

    @GetMapping("/healthz")
    public String health() {
        return "worker-id " + ids.workerId();
    }

    @PostMapping("/api/users")
    @ResponseStatus(HttpStatus.CREATED)
    public String createUser(@Valid @RequestBody NewUser user) {
        return Long.toString(follows.createUser(user.handle()));
    }

    @PostMapping("/api/tweets")
    @ResponseStatus(HttpStatus.CREATED)
    public Tweet publish(@RequestHeader("X-User") long me, @Valid @RequestBody NewTweet tweet) {
        return tweets.publish(me, tweet.body());
    }

    @GetMapping("/api/tweets/{id}")
    public Tweet get(@PathVariable long id) {
        return tweets.get(id);
    }

    @DeleteMapping("/api/tweets/{id}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void delete(@RequestHeader("X-User") long me, @PathVariable long id) {
        tweets.delete(id, me);
    }

    @PutMapping("/api/follows/{target}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void follow(@RequestHeader("X-User") long me, @PathVariable long target) {
        follows.follow(me, target);
    }

    @DeleteMapping("/api/follows/{target}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void unfollow(@RequestHeader("X-User") long me, @PathVariable long target) {
        follows.unfollow(me, target);
    }

    /** next es el id del último tweet: la página siguiente pide before=next. */
    @GetMapping("/api/timeline")
    public Page timeline(@RequestHeader("X-User") long me,
            @RequestParam(defaultValue = "9223372036854775807") long before,
            @RequestParam(defaultValue = "20") int limit) {
        int size = Math.clamp(limit, 1, 100);
        List<Tweet> page = timelines.page(me, before, size);
        return new Page(page, page.size() < size ? null : page.getLast().id());
    }

    @PutMapping("/api/tweets/{id}/like")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void like(@RequestHeader("X-User") long me, @PathVariable long id) {
        likes.like(me, id);
    }

    @DeleteMapping("/api/tweets/{id}/like")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void unlike(@RequestHeader("X-User") long me, @PathVariable long id) {
        likes.unlike(me, id);
    }
}
