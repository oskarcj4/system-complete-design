"""El catálogo que ven las torres: un número por película conocida, sus géneros y su stock de mentira."""
import numpy as np
import pandas as pd

from reco import config


class Catalogo:
    """Las películas del catálogo. Solo las del entrenamiento tienen número propio; el 0 es «desconocida»."""

    def __init__(self, peliculas: pd.DataFrame, train: pd.DataFrame):
        self.peliculas = peliculas.sort_values("movieId").reset_index(drop=True)
        conocidas = np.sort(train["movieId"].unique())
        self.idx = {int(m): i + 1 for i, m in enumerate(conocidas)}
        self.n_items = len(conocidas)
        self.generos = sorted({g for gs in self.peliculas["generos"] for g in gs})
        self._col = {g: j for j, g in enumerate(self.generos)}
        self._generos_de = {int(m): list(gs) for m, gs in zip(self.peliculas["movieId"],
                                                               self.peliculas["generos"])}

    def ids(self, movie_ids) -> np.ndarray:
        return np.array([self.idx.get(int(m), 0) for m in movie_ids], dtype=np.int64)

    def multi_hot(self, movie_ids) -> np.ndarray:
        """Una fila por película, un 1 por género, dividida por cuántos géneros tiene."""
        x = np.zeros((len(movie_ids), len(self.generos)), dtype=np.float32)
        for i, m in enumerate(movie_ids):
            gs = self._generos_de.get(int(m), [])
            for g in gs:
                x[i, self._col[g]] = 1.0 / len(gs)
        return x

    def tabla_generos(self) -> np.ndarray:
        """La fila de géneros de cada número: la 0 queda en ceros."""
        por_numero = sorted(self.idx, key=self.idx.get)
        return np.vstack([np.zeros((1, len(self.generos)), np.float32), self.multi_hot(por_numero)])


def en_stock(movie_ids, fraccion: float = config.STOCK, semilla: int = config.SEMILLA) -> np.ndarray:
    """Un stock inventado pero estable: la misma película queda igual en cada corrida."""
    orden = np.sort(np.asarray(movie_ids))
    rng = np.random.default_rng(semilla)
    marca = dict(zip(orden.tolist(), (rng.random(len(orden)) < fraccion).tolist()))
    return np.array([marca[int(m)] for m in movie_ids], dtype=bool)
