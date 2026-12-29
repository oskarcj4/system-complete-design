package lab.docs.ot;

import lab.docs.ot.TextOp.Delete;
import lab.docs.ot.TextOp.Insert;
import lab.docs.ot.TextOp.Part;
import lab.docs.ot.TextOp.Retain;

/**
 * La función de OT. Dadas a y b escritas sobre el mismo documento, devuelve a' (a, después de b) y b'
 * (b, después de a), de modo que aplicar a y luego b' da lo mismo que aplicar b y luego a'. Eso es TP1.
 */
public final class Transform {

    public record Pair(TextOp a, TextOp b) {
    }

    private Transform() {
    }

    /** Recorre una operación permitiendo consumir un componente de a pedazos. */
    private static final class Reader {

        private final TextOp op;
        private int index;
        private int used;

        Reader(TextOp op) {
            this.op = op;
        }

        Part peek() {
            return index < op.parts().size() ? op.parts().get(index) : null;
        }

        /** Lo que falta del componente actual. Al final de la operación se conserva sin límite. */
        int left() {
            return switch (peek()) {
                case null -> Integer.MAX_VALUE;
                case Retain r -> r.n() - used;
                case Delete d -> d.n() - used;
                case Insert i -> 0;
            };
        }

        String takeInsert() {
            String text = ((Insert) peek()).text();
            index++;
            return text;
        }

        void take(int n) {
            if (peek() == null) {
                return;
            }
            if (n == left()) {
                index++;
                used = 0;
            } else {
                used += n;
            }
        }
    }

    /**
     * @param aFirst si las dos insertan en la misma posición, cuál queda antes. El servidor y el cliente pasan
     *               false con a = lo nuevo y b = lo que ya está en el log: gana el lugar lo que llegó primero.
     */
    public static Pair transform(TextOp a, TextOp b, boolean aFirst) {
        Reader ra = new Reader(a);
        Reader rb = new Reader(b);
        TextOp.Builder a2 = TextOp.builder();
        TextOp.Builder b2 = TextOp.builder();
        while (ra.peek() != null || rb.peek() != null) {
            if (ra.peek() instanceof Insert && (aFirst || !(rb.peek() instanceof Insert))) {
                String text = ra.takeInsert();
                a2.insert(text);
                b2.retain(text.length());
                continue;
            }
            if (rb.peek() instanceof Insert) {
                String text = rb.takeInsert();
                b2.insert(text);
                a2.retain(text.length());
                continue;
            }
            int n = Math.min(ra.left(), rb.left());
            boolean aDeletes = ra.peek() instanceof Delete;
            boolean bDeletes = rb.peek() instanceof Delete;
            if (!aDeletes && !bDeletes) {
                a2.retain(n);
                b2.retain(n);
            } else if (aDeletes && !bDeletes) {
                a2.delete(n);
            } else if (!aDeletes) {
                b2.delete(n);
            }
            // Si las dos borran lo mismo, ninguna de las transformadas tiene que volver a borrarlo.
            ra.take(n);
            rb.take(n);
        }
        return new Pair(a2.build(), b2.build());
    }
}
