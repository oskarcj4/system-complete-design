package lab.docs.ot;

import java.util.ArrayList;
import java.util.List;

import tools.jackson.databind.JsonNode;

/** El formato de la red y del log, el de ot.js: un número positivo conserva, un texto inserta, un negativo borra. */
public final class OpJson {

    public static final int MAX_PARTS = 10_000;
    public static final int MAX_INSERT = 200_000;

    private OpJson() {
    }

    public static TextOp read(JsonNode array) {
        if (array == null || !array.isArray() || array.size() > MAX_PARTS) {
            throw new IllegalArgumentException("op tiene que ser un arreglo de hasta " + MAX_PARTS + " componentes");
        }
        TextOp.Builder op = TextOp.builder();
        int inserted = 0;
        long walked = 0;
        for (JsonNode part : array) {
            if (part.isString()) {
                inserted += part.stringValue().length();
                op.insert(part.stringValue());
            } else if (part.isIntegralNumber() && part.canConvertToInt()) {
                int n = part.intValue();
                walked += Math.abs((long) n);
                if (n > 0) {
                    op.retain(n);
                } else {
                    op.delete(-n);
                }
            } else {
                throw new IllegalArgumentException("componente inválido: " + part);
            }
        }
        if (inserted > MAX_INSERT || walked > Integer.MAX_VALUE / 2) {
            throw new IllegalArgumentException("operación demasiado grande");
        }
        return op.build();
    }

    public static List<Object> write(TextOp op) {
        List<Object> out = new ArrayList<>(op.parts().size());
        for (TextOp.Part p : op.parts()) {
            out.add(switch (p) {
                case TextOp.Retain r -> r.n();
                case TextOp.Insert i -> i.text();
                case TextOp.Delete d -> -d.n();
            });
        }
        return out;
    }
}
