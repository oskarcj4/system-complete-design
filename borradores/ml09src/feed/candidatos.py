"""Las tres fuentes de candidatos, como funciones puras, y la mezcla que las junta."""
import numpy as np

from feed import config


def por_popular(populares: list[tuple[int, float]]) -> dict[int, float]:
    return {m: s for m, s in populares[: config.POR_FUENTE]}


def por_item(recientes: list[int], vecinos: dict[int, list], n: int = config.POR_FUENTE) -> dict[int, float]:
    """Suma los cosenos de los vecinos de lo que le gustó: lo que se parece a varias cosas suma más."""
    total: dict[int, float] = {}
    for m in recientes:
        for otro, cos in vecinos.get(m, []):
            total[otro] = total.get(otro, 0.0) + cos
    mejores = sorted(total.items(), key=lambda kv: (-kv[1], kv[0]))
    return dict(mejores[:n])


class Vectorial:
    """Búsqueda exacta: el vector de la persona es el promedio de lo que le gustó."""

    def __init__(self, ids: np.ndarray, v: np.ndarray):
        self.ids, self.v = ids, v
        self.pos = {int(m): i for i, m in enumerate(ids)}

    def buscar(self, recientes: list[int], n: int = config.POR_FUENTE) -> dict[int, float]:
        filas = [self.pos[m] for m in recientes if m in self.pos]
        if not filas:
            return {}
        q = self.v[filas].mean(axis=0)
        norma = float(np.linalg.norm(q))
        if norma == 0:
            return {}
        puntajes = self.v @ (q / norma)
        n = min(n, len(puntajes))
        top = np.argpartition(-puntajes, n - 1)[:n]
        return {int(self.ids[i]): float(puntajes[i]) for i in top}


def mezclar(fuentes: dict[str, dict[int, float]]) -> dict[int, dict[str, float]]:
    """película -> {fuente: puntaje}. Una película que salió por dos caminos conserva los dos puntajes."""
    salida: dict[int, dict[str, float]] = {}
    for nombre, lista in fuentes.items():
        for m, s in lista.items():
            salida.setdefault(m, {})[nombre] = s
    return salida


def quitar(candidatos: dict[int, dict], vistos: set[int], retiradas: set[int]) -> dict[int, dict]:
    """Los filtros duros: lo que ya vio y lo que se retiró del catálogo."""
    return {m: p for m, p in candidatos.items() if m not in vistos and m not in retiradas}
