package lab.twitter.tweets;

public class NotFoundException extends RuntimeException {

    public NotFoundException(String what) {
        super(what + " no existe");
    }
}
