package lab.chat.session;

import java.util.Collection;
import java.util.List;
import java.util.Optional;
import java.util.concurrent.ConcurrentHashMap;

import org.springframework.stereotype.Component;
import org.springframework.web.socket.CloseStatus;

/** Igual que antes, y además detiene el hilo escritor de la conexión que sale del mapa. */
@Component
public class LocalSessions {

    private final ConcurrentHashMap<String, ClientSession> byUser = new ConcurrentHashMap<>();

    public Optional<ClientSession> put(ClientSession session) {
        return Optional.ofNullable(byUser.put(session.user(), session));
    }

    public Optional<ClientSession> get(String user) {
        return Optional.ofNullable(byUser.get(user));
    }

    public void remove(ClientSession session) {
        byUser.remove(session.user(), session);
        session.close(CloseStatus.NORMAL);
    }

    public Collection<ClientSession> all() {
        return List.copyOf(byUser.values());
    }
}
