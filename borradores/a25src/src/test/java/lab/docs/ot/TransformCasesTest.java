package lab.docs.ot;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import org.junit.jupiter.api.Test;

class TransformCasesTest {

    @Test
    void dosInsercionesEnElMismoLugarQuedaPrimeroElDelLog() {
        TextOp mio = TextOp.builder().retain(2).insert("X").build();
        TextOp delLog = TextOp.builder().retain(2).insert("Y").build();

        Transform.Pair t = Transform.transform(mio, delLog, false);

        assertThat(t.a().apply(delLog.apply("abcd"))).isEqualTo("abYXcd");
        assertThat(t.b().apply(mio.apply("abcd"))).isEqualTo("abYXcd");
    }

    @Test
    void dosBorradosSolapadosNoBorranDosVeces() {
        TextOp a = TextOp.builder().retain(1).delete(3).build();   // borra bcd
        TextOp b = TextOp.builder().retain(2).delete(3).build();   // borra cde

        Transform.Pair t = Transform.transform(a, b, false);

        assertThat(t.a()).isEqualTo(TextOp.builder().retain(1).delete(1).build());   // solo queda b
        assertThat(t.b()).isEqualTo(TextOp.builder().retain(1).delete(1).build());   // solo queda e
        assertThat(t.a().apply(b.apply("abcdef"))).isEqualTo("af");
        assertThat(t.b().apply(a.apply("abcdef"))).isEqualTo("af");
    }

    @Test
    void unInsertDentroDeUnBorradoSobrevive() {
        TextOp insert = TextOp.builder().retain(2).insert("X").build();
        TextOp delete = TextOp.builder().retain(1).delete(3).build();

        Transform.Pair t = Transform.transform(insert, delete, false);

        assertThat(t.a().apply(delete.apply("abcdef"))).isEqualTo("aXef");
        assertThat(t.b().apply(insert.apply("abcdef"))).isEqualTo("aXef");
    }

    @Test
    void noSePuedePartirUnEmoji() {
        assertThatThrownBy(() -> TextOp.builder().retain(2).insert("x").build().apply("a😀"))
                .isInstanceOf(IllegalArgumentException.class);
    }
}
