"""El simulador de clics. Sabe el CTR real; las políticas no."""

import numpy as np


class Entorno:
    """K brazos, n impresiones. El azar se sortea entero al construirlo."""

    def __init__(self, ctr, n, semilla, cambio=None):
        rng = np.random.default_rng(semilla)
        self.n = n
        # Una fila por impresión: todas las políticas enfrentan la misma suerte.
        self.suerte = rng.random((n, len(ctr)))
        self.tabla = np.tile(np.asarray(ctr, dtype=float), (n, 1))
        if cambio is not None:
            desde, nuevos = cambio
            self.tabla[desde:] = np.asarray(nuevos, dtype=float)

    @property
    def brazos(self):
        return self.tabla.shape[1]

    def clic(self, t, brazo):
        """1 si en la impresión t ese brazo recibe un clic."""
        return int(self.suerte[t, brazo] < self.tabla[t, brazo])

    def arrepentimiento(self, t, brazo):
        """Clics esperados que se pierden por no jugar el mejor brazo de ese momento."""
        fila = self.tabla[t]
        return float(fila.max() - fila[brazo])
