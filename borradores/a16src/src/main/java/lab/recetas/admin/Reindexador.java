package lab.recetas.admin;

import java.io.IOException;
import lab.recetas.indice.Administrador;
import lab.recetas.indice.Destinos;
import org.springframework.stereotype.Component;

/** Crear, escribir en los dos, rellenar, y recién entonces mover el alias. */
@Component
public class Reindexador {

    private final Administrador administrador;
    private final Destinos destinos;
    private final Relleno relleno;

    public Reindexador(Administrador administrador, Destinos destinos, Relleno relleno) {
        this.administrador = administrador;
        this.destinos = destinos;
        this.relleno = relleno;
    }

    public long construir(String nombre, String definicion) throws Exception {
        administrador.crear(nombre, definicion);
        // Desde aquí el relay escribe también en el nuevo: nada de lo que cambie se pierde.
        destinos.agregar(nombre);
        try {
            long escritas = relleno.rellenar(nombre);
            administrador.refrescar(nombre);
            destinos.marcarListo(nombre);
            return escritas;
        } catch (Exception e) {
            destinos.quitar(nombre);
            administrador.borrar(nombre);
            throw e;
        }
    }

    /** El anterior sigue recibiendo escrituras: volver atrás es activarlo otra vez. */
    public void activar(String nombre) throws IOException {
        if (!destinos.listo(nombre)) {
            throw new IllegalStateException(nombre + " no está listo: su relleno no terminó");
        }
        administrador.moverAlias(nombre);
    }

    /** El activo no se retira: las búsquedas se quedarían sin alias. Activa otro primero. */
    public void retirar(String nombre) throws IOException {
        if (administrador.activo(nombre)) {
            throw new IllegalStateException(nombre + " es el índice activo: activa otro antes de retirarlo");
        }
        destinos.quitar(nombre);
        administrador.borrar(nombre);
    }
}
