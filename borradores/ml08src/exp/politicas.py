"""Las dos políticas que se evalúan sin lanzarlas."""
import numpy as np

from exp.obd import Registro


def mas_popular(r: Registro, suavizado: float = 100.0) -> int:
    """El ítem con mejor CTR suavizado hacia la media: la línea base de ML01."""
    n_items = int(r.item.max()) + 1
    vistas = np.bincount(r.item, minlength=n_items)
    clics = np.bincount(r.item, weights=r.clic, minlength=n_items)
    media = r.clic.mean()
    nota = (clics + suavizado * media) / (vistas + suavizado)
    nota[vistas == 0] = -1.0
    return int(np.argmax(nota))


def prob_uniforme(r: Registro, n_items: int) -> np.ndarray:
    return np.full(len(r), 1 / n_items)


def prob_fija(r: Registro, item: int) -> np.ndarray:
    return (r.item == item).astype(float)
