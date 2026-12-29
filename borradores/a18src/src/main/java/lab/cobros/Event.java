package lab.cobros;

/**
 * Lo que viaja por el log. eventId identifica el hecho (no el mensaje): el mismo cobro publicado dos veces
 * lleva el mismo. version cuenta los eventos de un cliente, para notar si uno se adelantó a otro.
 */
public record Event(String eventId, String type, String customerId, long version, String period, Integer priceCents) {

    public static final String CHARGE_DUE = "cobro.pedido";
    public static final String PRICE_CHANGED = "precio.cambiado";
}
