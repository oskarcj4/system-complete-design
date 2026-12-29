"""Entrena el ranker repasando los eventos en orden: cada fila usa solo lo que se sabía en ese instante."""
import lightgbm as lgb
import numpy as np
import pandas as pd

from feed import candidatos, config, features, offline, ranker

NEGATIVOS = 4


class Memoria:
    """El mismo estado que vive en Redis, pero en diccionarios, para repasar el pasado."""

    def __init__(self, peliculas: dict):
        self.peliculas = peliculas
        self.usuarios: dict[int, features.Usuario] = {}
        self.items: dict[int, features.Item] = {}

    def usuario(self, u: int) -> features.Usuario:
        return self.usuarios.setdefault(u, features.Usuario())

    def item(self, m: int) -> features.Item:
        return self.items.setdefault(m, features.Item())

    def aplicar(self, user_id: int, movie_id: int, rating: float) -> None:
        generos = self.peliculas.get(movie_id, {}).get("generos", [])
        features.aplicar(self.usuario(user_id), self.item(movie_id), movie_id, rating, generos)

    def populares(self, n: int = config.POR_FUENTE) -> list[tuple[int, float]]:
        orden = sorted(self.items.items(), key=lambda kv: (-kv[1].positivos, kv[0]))
        return [(m, float(i.positivos)) for m, i in orden[:n]]


def candidatos_de(mem: Memoria, user_id: int, populares: list, vecinos: dict, vect: candidatos.Vectorial) -> dict:
    u = mem.usuario(user_id)
    fuentes = {"popular": candidatos.por_popular(populares), "item_item": candidatos.por_item(u.recientes, vecinos),
               "vectorial": vect.buscar(u.recientes)}
    return candidatos.quitar(candidatos.mezclar(fuentes), u.vistos, set())


def filas_de(mem: Memoria, user_id: int, cands: dict, orden: list[int]) -> list[list[float]]:
    u = mem.usuario(user_id)
    return [features.fila(u, mem.item(m), mem.peliculas.get(m, {}).get("generos", []), cands[m]) for m in orden]


def ejemplos(base: pd.DataFrame, tramo: pd.DataFrame, peliculas: dict, vecinos: dict,
             vect: candidatos.Vectorial) -> tuple[np.ndarray, np.ndarray]:
    """Por cada positivo que estaba entre los candidatos: él (1) y cuatro candidatos al azar (0)."""
    mem = Memoria(peliculas)
    for e in base.itertuples():
        mem.aplicar(e.user_id, e.movie_id, e.rating)
    rng = np.random.default_rng(config.SEMILLA)
    x, y, populares = [], [], mem.populares()
    for n, e in enumerate(tramo.itertuples()):
        if n % 500 == 0:
            populares = mem.populares()
        if e.rating >= config.UMBRAL_POSITIVO:
            cands = candidatos_de(mem, e.user_id, populares, vecinos, vect)
            if e.movie_id in cands:
                otros = sorted(m for m in cands if m != e.movie_id)
                neg = rng.choice(otros, size=min(NEGATIVOS, len(otros)), replace=False)
                orden = [e.movie_id] + [int(m) for m in neg]
                x += filas_de(mem, e.user_id, cands, orden)
                y += [1] + [0] * len(neg)
        mem.aplicar(e.user_id, e.movie_id, e.rating)   # recién ahora el evento existe
    return np.asarray(x, dtype=float), np.asarray(y)


def ajustar(x: np.ndarray, y: np.ndarray, arboles: int, hojas: int) -> lgb.Booster:
    m = lgb.LGBMClassifier(n_estimators=arboles, num_leaves=hojas, learning_rate=0.05,
                           random_state=config.SEMILLA, deterministic=True, verbose=-1)
    m.fit(x, y, feature_name=features.NOMBRES)
    return m.booster_


def entrenar(base: pd.DataFrame, tramo: pd.DataFrame, peliculas: dict, romper: bool = False) -> None:
    """v1 es el modelo que sirve; v2 es el candidato del canary. Con romper, v2 aprende etiquetas al azar."""
    ids, v = offline.cargar_vectores()
    x, y = ejemplos(base, tramo, peliculas, offline.cargar_vecinos(), candidatos.Vectorial(ids, v))
    if len(np.unique(y)) < 2:
        raise ValueError("no hay ejemplos de las dos clases: revisa la descarga")
    y2 = np.random.default_rng(config.SEMILLA).permutation(y) if romper else y
    config.MODELOS.mkdir(parents=True, exist_ok=True)
    ajustar(x, y, 100, 31).save_model(str(ranker.ruta("v1")))
    ajustar(x, y2, 200, 31).save_model(str(ranker.ruta("v2")))
    print(f"{len(y)} filas, {int(y.sum())} positivas; v1 y v2 en {config.MODELOS}" + (" (v2 rota)" if romper else ""))
