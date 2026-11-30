"""Entrenar ALS y BPR con implicit, guardar sus factores y recomendar con ellos."""
import json
import time

import numpy as np
import pandas as pd
from implicit.cpu.als import AlternatingLeastSquares
from implicit.cpu.bpr import BayesianPersonalizedRanking
from scipy import sparse
from threadpoolctl import threadpool_limits

from reco import config, diversidad, evaluar, matriz, partir

MODELOS = ("als", "bpr")


def confianza(m, alpha: float) -> sparse.csr_matrix:
    """C = 1 + α · r en cada positivo. Las celdas vacías valen 1 sin guardarse: implicit lo supone solo."""
    c = sparse.csr_matrix(m, dtype=np.float32, copy=True)
    c.data = 1.0 + alpha * c.data
    return c


def entrenar(nombre: str, m, params: dict, semilla: int = config.SEMILLA):
    """U, V y los segundos que tardó. Quien no tiene positivos queda con una fila de ceros en U."""
    with threadpool_limits(1, "blas"):
        if nombre == "als":
            modelo = AlternatingLeastSquares(
                factors=params["factores"], regularization=params["regularizacion"], alpha=1.0,
                iterations=params["iteraciones"], random_state=semilla)
            datos = confianza(m, params["alpha"])
        elif nombre == "bpr":
            modelo = BayesianPersonalizedRanking(
                factors=params["factores"], learning_rate=params["tasa"],
                regularization=params["regularizacion"], iterations=params["iteraciones"],
                random_state=semilla)
            datos = sparse.csr_matrix(m, dtype=np.float32)
        else:
            raise ValueError(f"modelo desconocido: {nombre}")
        t0 = time.perf_counter()
        modelo.fit(datos, show_progress=False)
    U = np.array(modelo.user_factors)
    U[np.diff(datos.indptr) == 0] = 0
    return U, np.asarray(modelo.item_factors), time.perf_counter() - t0


class Factores:
    """Los factores de un modelo, con el id de MovieLens que corresponde a cada fila."""

    def __init__(self, U, V, usuarios, items, params: dict | None = None, nombre: str = ""):
        self.U, self.V = U, V
        self.usuarios, self.items = np.asarray(usuarios), np.asarray(items)
        self.params, self.nombre = params or {}, nombre
        self.fila = {int(u): i for i, u in enumerate(self.usuarios)}

    def indices(self, movie_ids) -> np.ndarray:
        """Las columnas de V de esas películas; las que no estaban en el entrenamiento no tienen."""
        ids = np.fromiter(movie_ids, dtype=self.items.dtype)
        pos = np.clip(np.searchsorted(self.items, ids), 0, len(self.items) - 1)
        return pos[self.items[pos] == ids]

    def puntajes(self, usuario: int) -> np.ndarray | None:
        """None si no tiene fila en U, o si su fila es de ceros: no tenía positivos."""
        i = self.fila.get(int(usuario))
        if i is None or not self.U[i].any():
            return None
        return self.V @ self.U[i]


def top_k(puntaje: np.ndarray, excluir, k: int) -> np.ndarray:
    """Los índices de los k puntajes más altos, sin los excluidos; a igual puntaje, el índice menor."""
    p = np.asarray(puntaje, dtype=np.float64).copy()
    p[np.asarray(excluir, dtype=np.int64)] = -np.inf
    k = min(k, int(np.isfinite(p).sum()))
    return np.lexsort((np.arange(len(p)), -p))[:k]


def elegir(p: np.ndarray, excluir, V: np.ndarray, k: int, peso: float = 0.0,
           candidatos: int = config.CANDIDATOS) -> np.ndarray:
    """Sin peso, los k mejores. Con peso, MMR sobre los mejores candidatos."""
    if peso == 0:
        return top_k(p, excluir, k)
    cand = top_k(p, excluir, max(k, candidatos))
    return diversidad.mmr(cand, p[cand], V, k, peso)


def recomendador(f: Factores, relleno: evaluar.Recomendador, peso: float = 0.0) -> evaluar.Recomendador:
    def recomendar(usuario: int, vistos: set, k: int) -> list:
        p = f.puntajes(usuario)
        if p is None:
            return relleno(usuario, vistos, k)
        lista = [int(x) for x in f.items[elegir(p, f.indices(vistos), f.V, k, peso)]]
        if len(lista) < k:
            lista += relleno(usuario, vistos | set(lista), k - len(lista))
        return lista

    return recomendar


def elegidos(nombre: str, modo: str = "por-usuario") -> dict:
    """Los hiperparámetros por defecto, pisados por los que eligió reco buscar si ya corrió."""
    base = dict(config.ALS if nombre == "als" else config.BPR)
    archivo = config.MODELOS / f"elegidos-{modo}.json"
    if archivo.exists():
        base |= json.loads(archivo.read_text(encoding="utf-8")).get(nombre, {})
    return base


def ruta(modo: str, nombre: str):
    return config.MODELOS / modo / f"{nombre}.npz"


def guardar(modo: str, nombre: str) -> Factores:
    params = elegidos(nombre, modo)
    train, _ = partir.cargar(modo)
    m, usuarios, items = matriz.construir(train)
    U, V, segundos = entrenar(nombre, m, params)
    destino = ruta(modo, nombre)
    destino.parent.mkdir(parents=True, exist_ok=True)
    np.savez(destino, U=U, V=V, usuarios=usuarios, items=items, params=json.dumps(params), nombre=nombre)
    print(f"{nombre}: {json.dumps(params)}")
    print(f"U {U.shape[0]} × {U.shape[1]}, V {V.shape[0]} × {V.shape[1]}: {(U.nbytes + V.nbytes) / 1e6:.2f} MB")
    print(f"entrenamiento: {segundos:.1f} s")
    print("guardado en", destino)
    return Factores(U, V, usuarios, items, params, nombre)


def cargar(modo: str, nombre: str) -> Factores:
    z = np.load(ruta(modo, nombre))
    return Factores(z["U"], z["V"], z["usuarios"], z["items"], json.loads(str(z["params"])), str(z["nombre"]))


def mostrar(modo: str, nombre: str, usuario: int, k: int = config.K, peso: float = 0.0):
    f = cargar(modo, nombre)
    p = f.puntajes(usuario)
    if p is None:
        raise SystemExit(f"el usuario {usuario} no tiene vector: no estaba en el entrenamiento o no tiene positivos")
    train, _ = partir.cargar(modo)
    titulos = pd.read_parquet(config.PARQUET / "peliculas.parquet").set_index("movieId")["titulo"]
    vistos = set(train.loc[train["userId"] == usuario, "movieId"].tolist())
    print(f"usuario {usuario}, {nombre}, diversidad {peso}: {len(vistos)} películas en el entrenamiento\n")
    for i in elegir(p, f.indices(vistos), f.V, k, peso):
        print(f"{p[i]:>8.4f}  {int(f.items[i]):>6}  {titulos[int(f.items[i])]}")
