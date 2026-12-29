package lab.chat.routing;

import tools.jackson.databind.JsonNode;

/**
 * Lo que un pod le dice a otro por Pub/Sub.
 * wake: hay algo en el buzón de user. frame: escríbele esto. evict: cierra su conexión anterior a epoch.
 * El texto de un mensaje nunca viaja aquí: si el aviso se pierde, no se pierde nada.
 */
public record Envelope(String kind, String user, long epoch, JsonNode frame) {
}
