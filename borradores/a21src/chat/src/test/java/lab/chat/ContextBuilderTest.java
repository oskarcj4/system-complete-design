package lab.chat;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.List;
import lab.chat.context.ContextBuilder;
import lab.chat.context.Exchange;
import lab.chat.context.Window;
import lab.chat.store.MessageRow;
import org.junit.jupiter.api.Test;

class ContextBuilderTest {

    /** 36 caracteres: 9 + 4 = 13 tokens estimados cada texto, 26 por par. */
    private static Exchange pair(long id) {
        String text = "x".repeat(36);
        return new Exchange(id, text, text);
    }

    @Test
    void estimaUnTokenCadaCuatroCaracteresMasCuatro() {
        assertThat(ContextBuilder.estimate("x".repeat(36))).isEqualTo(13);
        assertThat(ContextBuilder.estimate("x".repeat(37))).isEqualTo(14);
    }

    @Test
    void entranLosParesMasNuevosYSalenLosViejos() {
        int base = ContextBuilder.build("", 0, List.of(), "hola", 1000).estimated();
        Window window = ContextBuilder.build("", 0, List.of(pair(2), pair(4), pair(6)), "hola", base + 52);

        assertThat(window.dropped()).extracting(Exchange::assistantId).containsExactly(2L);
        assertThat(window.messages()).hasSize(6);          // sistema, dos pares y la pregunta
        assertThat(window.estimated()).isEqualTo(base + 52);
    }

    @Test
    void loResumidoNoVuelveAEntrarEntero() {
        Window window = ContextBuilder.build("Se habló de trenes.", 4,
                List.of(pair(2), pair(4), pair(6)), "hola", 1000);

        assertThat(window.messages()).hasSize(4);
        assertThat(window.messages().getFirst().getText()).contains("Se habló de trenes.");
        assertThat(window.dropped()).isEmpty();
    }

    @Test
    void unaRespuestaCortadaSeMarcaYUnaVaciaSeDescartaConSuPregunta() {
        var rows = List.of(
                new MessageRow(1, "user", "uno", "complete", null, null, null),
                new MessageRow(2, "assistant", "a medi", "cancelled", 1L, null, null),
                new MessageRow(3, "user", "dos", "complete", null, null, null),
                new MessageRow(4, "assistant", "", "error", 3L, null, null));

        assertThat(ContextBuilder.exchanges(rows))
                .containsExactly(new Exchange(2, "uno", "a medi [respuesta interrumpida]"));
    }
}
