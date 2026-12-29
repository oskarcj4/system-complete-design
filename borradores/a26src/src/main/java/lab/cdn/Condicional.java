package lab.cdn;

/** La comparación de If-None-Match que pide HTTP: débil, sobre una lista separada por comas. */
final class Condicional {

    private Condicional() {
    }

    static boolean coincide(String ifNoneMatch, String etag) {
        if (ifNoneMatch == null) {
            return false;
        }
        for (String parte : ifNoneMatch.split(",")) {
            String candidato = parte.strip();
            if (candidato.startsWith("W/")) {
                candidato = candidato.substring(2);
            }
            if (candidato.equals("*") || candidato.equals(etag)) {
                return true;
            }
        }
        return false;
    }
}
