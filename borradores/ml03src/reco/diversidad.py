"""Diversidad: reordenar con MMR usando los factores, y medir qué tan distintos son los géneros de una lista."""
import itertools

import numpy as np


def similitudes(V: np.ndarray, idx) -> np.ndarray:
    """El coseno entre los factores de cada par de películas candidatas."""
    X = V[idx].astype(np.float64)
    n = np.linalg.norm(X, axis=1, keepdims=True)
    X = X / np.where(n == 0, 1.0, n)
    return X @ X.T


def mmr(candidatos, relevancia, V: np.ndarray, k: int, peso: float) -> np.ndarray:
    """En cada paso, la candidata con más (1 − peso) · relevancia − peso · parecido a lo ya elegido."""
    rel = np.asarray(relevancia, dtype=np.float64)
    rango = rel.max() - rel.min()
    rel = (rel - rel.min()) / rango if rango > 0 else np.ones_like(rel)
    S = similitudes(V, candidatos)
    parecido = np.zeros(len(rel))
    libres = np.ones(len(rel), dtype=bool)
    elegidas = []
    for _ in range(min(k, len(rel))):
        valor = np.where(libres, (1 - peso) * rel - peso * parecido, -np.inf)
        j = int(np.argmax(valor))
        elegidas.append(j)
        libres[j] = False
        parecido = np.maximum(parecido, S[j])
    return np.asarray(candidatos)[elegidas]


def de_generos(lista, generos: dict) -> float:
    """1 − el Jaccard medio entre los géneros de cada par: 0 si todas tienen los mismos géneros."""
    pares = list(itertools.combinations(lista, 2))
    if not pares:
        return 0.0
    total = 0.0
    for a, b in pares:
        ga, gb = set(generos.get(a, ())), set(generos.get(b, ()))
        union = ga | gb
        total += len(ga & gb) / len(union) if union else 1.0
    return 1 - total / len(pares)
