"""Lo que se calcula fuera de línea: vecinos ítem a ítem y un vector por película."""
import json

import numpy as np
import pandas as pd
from scipy import sparse
from scipy.sparse.linalg import svds

from feed import config


def matriz(e: pd.DataFrame) -> tuple[sparse.csr_matrix, np.ndarray]:
    """Usuarios por películas con 1 donde hubo un positivo. Devuelve también los ids de las columnas."""
    pos = e[e["rating"] >= config.UMBRAL_POSITIVO]
    usuarios, fila = np.unique(pos["user_id"].to_numpy(), return_inverse=True)
    ids, col = np.unique(pos["movie_id"].to_numpy(), return_inverse=True)
    m = sparse.csr_matrix((np.ones(len(pos)), (fila, col)), shape=(len(usuarios), len(ids)))
    m.data[:] = 1.0
    return m, ids


def vecinos(m: sparse.csr_matrix, ids: np.ndarray, n: int = config.VECINOS) -> dict[int, list]:
    """Coseno entre columnas: compras en común dividido por la raíz del producto de los totales."""
    comunes = (m.T @ m).toarray()
    totales = np.sqrt(np.diag(comunes))
    cos = comunes / np.outer(totales, totales)
    np.fill_diagonal(cos, 0.0)
    salida = {}
    for i, movie_id in enumerate(ids):
        orden = np.argsort(-cos[i], kind="stable")[:n]
        salida[int(movie_id)] = [[int(ids[j]), round(float(cos[i, j]), 5)] for j in orden if cos[i, j] > 0]
    return salida


def vectores(m: sparse.csr_matrix, d: int = config.DIMENSIONES) -> np.ndarray:
    """SVD truncada de la matriz: cada fila es el vector de una película, de largo 1."""
    d = min(d, min(m.shape) - 1)
    v0 = np.random.default_rng(config.SEMILLA).random(min(m.shape))
    _, _, vt = svds(m, k=d, v0=v0)
    v = vt.T
    normas = np.linalg.norm(v, axis=1, keepdims=True)
    return (v / np.where(normas == 0, 1, normas)).astype(np.float32)


def preparar(base: pd.DataFrame) -> None:
    """Guarda en datos/artefactos lo que la API y la carga de Redis necesitan."""
    config.ARTEFACTOS.mkdir(parents=True, exist_ok=True)
    m, ids = matriz(base)
    (config.ARTEFACTOS / "vecinos.json").write_text(json.dumps(vecinos(m, ids)), encoding="utf-8")
    np.savez(config.ARTEFACTOS / "vectores.npz", ids=ids, v=vectores(m))
    print(f"{len(ids)} películas con al menos un positivo, {m.nnz} pares usuario y película")


def cargar_vecinos() -> dict[int, list]:
    crudo = json.loads((config.ARTEFACTOS / "vecinos.json").read_text(encoding="utf-8"))
    return {int(k): v for k, v in crudo.items()}


def cargar_vectores() -> tuple[np.ndarray, np.ndarray]:
    z = np.load(config.ARTEFACTOS / "vectores.npz")
    return z["ids"], z["v"]
