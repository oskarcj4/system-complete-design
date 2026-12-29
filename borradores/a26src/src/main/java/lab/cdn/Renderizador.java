package lab.cdn;

/** Lo caro del origen. Las pruebas lo cambian por uno de mentira. */
public interface Renderizador {

    byte[] render(Foto foto, int ancho);
}
