"""Fuera de línea: recall de los candidatos y NDCG@10 de cada ranker contra lo popular, con intervalos."""
import math

import numpy as np
import pandas as pd

from feed import candidatos, config, entrenar, offline, ranker

K = 10


def ndcg_uno(lista: list[int], positivo: int) -> float:
    """Con un solo ítem relevante, el NDCG es 1 / log2(puesto + 1), y 0 si no está en los k primeros."""
    top = lista[:K]
    return 1.0 / math.log2(top.index(positivo) + 2) if positivo in top else 0.0


def intervalo(valores: list[float], repeticiones: int = 1000) -> tuple[float, float, float]:
    """Media y percentiles 2.5 y 97.5 de las medias de remuestras con reposición."""
    a = np.asarray(valores, dtype=float)
    rng = np.random.default_rng(config.SEMILLA)
    medias = a[rng.integers(0, len(a), size=(repeticiones, len(a)))].mean(axis=1)
    return float(a.mean()), float(np.percentile(medias, 2.5)), float(np.percentile(medias, 97.5))


def evaluar(base: pd.DataFrame, trafico: pd.DataFrame, peliculas: dict, maximo: int = 2000) -> None:
    """Repasa el tráfico: antes de aplicar cada positivo, pide la lista y mira si estaba."""
    ids, v = offline.cargar_vectores()
    vecinos, vect, rk = offline.cargar_vecinos(), candidatos.Vectorial(ids, v), ranker.Ranker.cargar()
    mem = entrenar.Memoria(peliculas)
    for e in base.itertuples():
        mem.aplicar(e.user_id, e.movie_id, e.rating)
    res: dict[str, list[float]] = {"candidatos": [], "popular": []} | {m: [] for m in rk.modelos}
    populares = mem.populares()
    for n, e in enumerate(trafico.itertuples()):
        if len(res["popular"]) >= maximo:
            break
        if n % 500 == 0:
            populares = mem.populares()
        u = mem.usuario(e.user_id)
        if e.rating >= config.UMBRAL_POSITIVO:
            cands = entrenar.candidatos_de(mem, e.user_id, populares, vecinos, vect)
            res["candidatos"].append(1.0 if e.movie_id in cands else 0.0)
            res["popular"].append(ndcg_uno([m for m, _ in populares if m not in u.vistos], e.movie_id))
            orden = sorted(cands)
            filas = entrenar.filas_de(mem, e.user_id, cands, orden)
            for version in rk.modelos:
                p = rk.puntuar(filas, version) if orden else []
                lista = [m for _, m in sorted(zip(p, orden), key=lambda t: (-t[0], t[1]))]
                res[version].append(ndcg_uno(lista, e.movie_id))
        mem.aplicar(e.user_id, e.movie_id, e.rating)
    print(f"{len(res['popular'])} positivos evaluados")
    for nombre, valores in res.items():
        media, lo, hi = intervalo(valores)
        etiqueta = "recall de candidatos" if nombre == "candidatos" else f"NDCG@{K} {nombre}"
        print(f"{etiqueta:24s} {media:.4f}  [{lo:.4f}, {hi:.4f}]")
        if nombre not in ("candidatos", "popular"):
            media, lo, hi = intervalo([a - b for a, b in zip(valores, res["popular"])])
            print(f"{'  menos popular':24s} {media:+.4f}  [{lo:+.4f}, {hi:+.4f}]")
