package lab.cdn;

import java.awt.Color;
import java.awt.GradientPaint;
import java.awt.Graphics2D;
import java.awt.image.BufferedImage;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.UncheckedIOException;
import java.time.Duration;
import java.util.Random;
import javax.imageio.ImageIO;
import org.springframework.stereotype.Component;

/** Dibuja un paisaje de formas a partir de una semilla y lo comprime a JPEG. */
@Component
public class Dibujante implements Renderizador {

    private final Duration latencia;
    private final Contadores contadores;

    public Dibujante(CdnProps props, Contadores contadores) {
        this.latencia = props.latencia();
        this.contadores = contadores;
    }

    @Override
    public byte[] render(Foto foto, int ancho) {
        contadores.render();
        esperar();
        int alto = ancho * 2 / 3;
        Random azar = new Random(foto.id() * 1_000L + foto.version());
        BufferedImage imagen = new BufferedImage(ancho, alto, BufferedImage.TYPE_INT_RGB);
        Graphics2D g = imagen.createGraphics();
        try {
            g.setPaint(new GradientPaint(0, 0, color(azar), 0, alto, color(azar)));
            g.fillRect(0, 0, ancho, alto);
            for (int i = 0; i < 12; i++) {
                int lado = ancho / 8 + azar.nextInt(ancho / 4);
                g.setColor(color(azar));
                g.fillOval(azar.nextInt(ancho) - lado / 2, azar.nextInt(alto) - lado / 2, lado, lado);
            }
        } finally {
            g.dispose();
        }
        try (ByteArrayOutputStream salida = new ByteArrayOutputStream()) {
            ImageIO.write(imagen, "jpg", salida);
            return salida.toByteArray();
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }

    private static Color color(Random azar) {
        return new Color(azar.nextInt(256), azar.nextInt(256), azar.nextInt(256));
    }

    private void esperar() {
        try {
            Thread.sleep(latencia);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new IllegalStateException("Render interrumpido", e);
        }
    }
}
