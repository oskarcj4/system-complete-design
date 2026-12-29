package lab.chat.session;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.dao.DataAccessException;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

import lab.chat.AppProps;
import lab.chat.mail.Mailbox;
import lab.chat.registry.SessionRegistry;

/** Los dos trabajos periódicos de un pod: renovar sus entradas y reenviar lo que nadie confirmó. */
@Component
public class Background {

    private static final Logger log = LoggerFactory.getLogger(Background.class);

    private final LocalSessions sessions;
    private final SessionRegistry registry;
    private final Mailbox mailbox;
    private final AppProps props;

    public Background(LocalSessions sessions, SessionRegistry registry, Mailbox mailbox, AppProps props) {
        this.sessions = sessions;
        this.registry = registry;
        this.mailbox = mailbox;
        this.props = props;
    }

    @Scheduled(fixedDelayString = "${app.heartbeat-ms}")
    void heartbeatOnSchedule() {
        if (props.background()) {
            heartbeat();
        }
    }

    @Scheduled(fixedDelayString = "${app.redeliver-every-ms}")
    void redeliverOnSchedule() {
        if (props.background()) {
            redeliver();
        }
    }

    public void heartbeat() {
        try {
            sessions.all().forEach(s -> registry.refresh(s.user(), s.epoch()));
        } catch (DataAccessException e) {
            log.warn("heartbeat sin Redis: {}", e.getMessage());
        }
    }

    /** No usa Redis: aunque el registro esté caído, lo pendiente de mis conexiones se entrega. */
    public void redeliver() {
        var users = sessions.all().stream().map(ClientSession::user).toList();
        for (String user : mailbox.withPending(users)) {
            sessions.get(user).ifPresent(s -> s.redeliverIfQuiet(props.redeliverAfter()));
        }
    }
}
