package lab.chat.gen;

import lab.chat.ChatProps;
import lab.chat.store.ConversationStore;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

@Component
class Sweeper {

    private static final Logger log = LoggerFactory.getLogger(Sweeper.class);

    private final ConversationStore store;
    private final ChatProps props;

    Sweeper(ConversationStore store, ChatProps props) {
        this.store = store;
        this.props = props;
    }

    @Scheduled(fixedDelayString = "10s")
    void closeAbandoned() {
        int closed = store.sweep(props.staleAfter());
        if (closed > 0) {
            log.warn("{} respuestas abandonadas pasaron a 'error'", closed);
        }
    }
}
