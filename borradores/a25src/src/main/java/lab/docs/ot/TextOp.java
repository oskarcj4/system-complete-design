package lab.docs.ot;

import java.util.ArrayList;
import java.util.List;

/**
 * Una operación recorre el documento de izquierda a derecha: conservar n caracteres, insertar un texto o borrar n.
 * Lo que queda después del último componente se conserva. Las posiciones son unidades UTF-16, como en JavaScript.
 */
public record TextOp(List<Part> parts) {

    public sealed interface Part permits Retain, Insert, Delete {
    }

    public record Retain(int n) implements Part {
    }

    public record Insert(String text) implements Part {
    }

    public record Delete(int n) implements Part {
    }

    /** Junta componentes en forma canónica, para que dos operaciones iguales se escriban igual. */
    public static final class Builder {

        private final List<Part> parts = new ArrayList<>();

        public Builder retain(int n) {
            if (n > 0) {
                if (last() instanceof Retain r) {
                    parts.set(parts.size() - 1, new Retain(r.n() + n));
                } else {
                    parts.add(new Retain(n));
                }
            }
            return this;
        }

        public Builder delete(int n) {
            if (n > 0) {
                if (last() instanceof Delete d) {
                    parts.set(parts.size() - 1, new Delete(d.n() + n));
                } else {
                    parts.add(new Delete(n));
                }
            }
            return this;
        }

        public Builder insert(String text) {
            if (!text.isEmpty()) {
                // Convención: en la misma posición, el insert va antes que el delete.
                int at = last() instanceof Delete ? parts.size() - 1 : parts.size();
                if (at > 0 && parts.get(at - 1) instanceof Insert i) {
                    parts.set(at - 1, new Insert(i.text() + text));
                } else {
                    parts.add(at, new Insert(text));
                }
            }
            return this;
        }

        private Part last() {
            return parts.isEmpty() ? null : parts.getLast();
        }

        public TextOp build() {
            // Conservar al final es implícito.
            if (last() instanceof Retain) {
                parts.removeLast();
            }
            return new TextOp(List.copyOf(parts));
        }
    }

    public static Builder builder() {
        return new Builder();
    }

    /** Cuántos caracteres del documento original recorre. */
    public int baseLength() {
        int n = 0;
        for (Part p : parts) {
            n += switch (p) {
                case Retain r -> r.n();
                case Delete d -> d.n();
                case Insert i -> 0;
            };
        }
        return n;
    }

    public String apply(String doc) {
        StringBuilder out = new StringBuilder(doc.length());
        int at = 0;
        for (Part p : parts) {
            switch (p) {
                case Retain r -> {
                    out.append(doc, at, boundary(doc, at + r.n()));
                    at += r.n();
                }
                case Insert i -> out.append(i.text());
                case Delete d -> {
                    boundary(doc, at + d.n());
                    at += d.n();
                }
            }
        }
        return out.append(doc, at, doc.length()).toString();
    }

    /** Un corte no puede caer fuera del documento ni entre las dos mitades de un emoji. */
    private static int boundary(String doc, int at) {
        if (at < 0 || at > doc.length()) {
            throw new IllegalArgumentException("la operación se sale del documento: " + at + " de " + doc.length());
        }
        if (at > 0 && at < doc.length()
                && Character.isHighSurrogate(doc.charAt(at - 1)) && Character.isLowSurrogate(doc.charAt(at))) {
            throw new IllegalArgumentException("la operación parte un carácter en la posición " + at);
        }
        return at;
    }
}
