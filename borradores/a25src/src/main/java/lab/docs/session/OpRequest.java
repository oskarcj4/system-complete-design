package lab.docs.session;

import java.util.UUID;

import tools.jackson.databind.JsonNode;

/** Un cambio de una pestaña, camino al dueño del documento. base es la revisión sobre la que se escribió. */
public record OpRequest(UUID doc, String clientId, String user, long seq, long base, JsonNode op) {
}
