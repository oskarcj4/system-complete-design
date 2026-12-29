package lab.chat.session;

import java.util.Collection;
import java.util.List;
import java.util.Optional;
import java.util.concurrent.ConcurrentHashMap;

import org.springframework.stereotype.Component;

/** Las conexiones que tiene este pod, una por persona. Se pierden con el pod, y está bien. */
@Component
public class LocalSessions {

    private final ConcurrentHashMap<String, ClientSession> byUser = new ConcurrentHashMap<>();

    /** Devuelve la conexión anterior de la misma persona, para que quien llama la cierre. */
    public Optional<ClientSession> put(ClientSession session) {
        return Optional.ofNullable(byUser.put(session.user(), session));
    }

    public Optional<ClientSession> get(String user) {
        return Optional.ofNullable(byUser.get(user));
    }

    /** Solo quita si la conexión registrada es esta: el cierre tardío de una vieja no saca a la nueva. */
    public void remove(ClientSession session) {
        byUser.remove(session.user(), session);
    }

    public Collection<ClientSession> all() {
        return List.copyOf(byUser.values());
    }
}
