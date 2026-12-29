package lab.chat.protocol;

import java.util.List;
import java.util.UUID;

/**
 * Lo que manda el teléfono. Un solo record para todos los tipos: cada uno usa sus campos.
 * send: id, to, text. delivered: seq. read: from, seq. status: ids. presence: user.
 */
public record ClientFrame(String type, UUID id, String to, String text, String from, Long seq,
        List<UUID> ids, String user) {
}
