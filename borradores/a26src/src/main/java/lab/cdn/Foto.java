package lab.cdn;

/** Una foto de la galería. La versión sube cada vez que se reemplaza. */
public record Foto(int id, int version) {

    /** ETag fuerte: la misma foto, versión y ancho producen siempre los mismos bytes. */
    public String etag(int ancho) {
        return "\"f" + id + "-v" + version + "-w" + ancho + "\"";
    }
}
