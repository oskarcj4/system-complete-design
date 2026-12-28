package lab.pasarela.web;

public record Merchant(long id, String name) {

    /** El atributo de la request donde ApiKeyFilter deja al comercio autenticado. */
    public static final String ATTRIBUTE = "merchant";
}
