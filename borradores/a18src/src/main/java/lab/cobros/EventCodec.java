package lab.cobros;

import org.springframework.stereotype.Component;

import tools.jackson.core.JacksonException;
import tools.jackson.databind.json.JsonMapper;

@Component
public class EventCodec {

    private final JsonMapper json;

    public EventCodec(JsonMapper json) {
        this.json = json;
    }

    public String write(Event event) {
        return json.writeValueAsString(event);
    }

    /** Un mensaje que no se puede leer no se arregla reintentando. */
    public Event read(String value) {
        try {
            Event event = json.readValue(value, Event.class);
            if (event.eventId() == null || event.type() == null || event.customerId() == null) {
                throw new InvalidEventException("faltan eventId, type o customerId");
            }
            return event;
        } catch (JacksonException e) {
            throw new InvalidEventException("no es un evento en JSON");
        }
    }

    public static final class InvalidEventException extends RuntimeException {
        InvalidEventException(String message) {
            super(message);
        }
    }
}
