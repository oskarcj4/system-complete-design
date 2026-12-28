package lab.docs.ot;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.Random;

import org.junit.jupiter.api.Test;

/** TP1 sobre miles de pares al azar. Sin Spring ni Docker. Una falla imprime la semilla para repetirla. */
class TransformPropertyTest {

    private static final String[] TOKENS = {"a", "b", " ", "ñ", "\n", "😀"};

    private static String text(Random random, int max) {
        var out = new StringBuilder();
        for (int i = random.nextInt(max + 1); i > 0; i--) {
            out.append(TOKENS[random.nextInt(TOKENS.length)]);
        }
        return out.toString();
    }

    /** Una operación válida sobre doc: avanza por caracteres enteros, nunca por medio emoji. */
    private static TextOp op(Random random, String doc) {
        var op = TextOp.builder();
        int at = 0;
        while (at < doc.length()) {
            int end = at;
            for (int i = random.nextInt(3) + 1; i > 0 && end < doc.length(); i--) {
                end += Character.charCount(doc.codePointAt(end));
            }
            switch (random.nextInt(4)) {
                case 0 -> op.insert(text(random, 2));          // no avanza
                case 1 -> {
                    op.delete(end - at);
                    at = end;
                }
                default -> {
                    op.retain(end - at);
                    at = end;
                }
            }
        }
        return op.insert(random.nextBoolean() ? text(random, 2) : "").build();
    }

    @Test
    void losDosOrdenesLleganAlMismoTexto() {
        for (int seed = 0; seed < 50_000; seed++) {
            var random = new Random(seed);
            String doc = text(random, 12);
            TextOp a = op(random, doc);
            TextOp b = op(random, doc);
            for (boolean aFirst : new boolean[] {true, false}) {
                Transform.Pair t = Transform.transform(a, b, aFirst);
                String ab = t.b().apply(a.apply(doc));
                String ba = t.a().apply(b.apply(doc));
                assertThat(ab).as("semilla %d, aFirst %s, doc %s, a %s, b %s", seed, aFirst, doc, a, b)
                        .isEqualTo(ba);
            }
        }
    }
}
