package lab.chat.store;

import java.util.UUID;

public record ConversationRow(UUID id, String title, String summary, long summaryUpto) {
}
