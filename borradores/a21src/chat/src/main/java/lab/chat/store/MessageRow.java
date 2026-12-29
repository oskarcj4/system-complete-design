package lab.chat.store;

public record MessageRow(
        long id,
        String role,
        String content,
        String status,
        Long replyTo,
        Integer promptTokens,
        Integer completionTokens) {
}
