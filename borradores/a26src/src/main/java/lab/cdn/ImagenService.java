package lab.cdn;

import org.springframework.stereotype.Service;

/** Versión tradicional: cada petición que llega genera su imagen. */
@Service
public class ImagenService {

    private final Renderizador renderizador;

    public ImagenService(Renderizador renderizador, CdnProps props) {
        this.renderizador = renderizador;
    }

    public byte[] obtener(Foto foto, int ancho) {
        return renderizador.render(foto, ancho);
    }
}
