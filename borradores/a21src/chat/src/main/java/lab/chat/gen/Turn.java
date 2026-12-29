package lab.chat.gen;

import java.util.UUID;

/** Los tres ids de una respuesta en curso. */
public record Turn(UUID conversation, long userId, long assistantId) {
}
