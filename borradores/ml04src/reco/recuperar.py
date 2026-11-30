"""Recuperar candidatos: el vector de la persona contra el índice, sin lo que ya vio, con relleno de lo popular."""
import numpy as np
import pandas as pd

from reco import catalogo, config, evaluar, indices, partir, popular, torres


class Espacio:
    """Los vectores de un modelo y las películas que entran al índice, en el orden de sus posiciones."""

    def __init__(self, vec: dict, solo_conocidas: bool = True):
        dentro = vec["en_train"] if solo_conocidas else np.ones(len(vec["peliculas"]), dtype=bool)
        self.movies = vec["peliculas"][dentro]
        self.V = vec["V"][dentro]
        self.U = vec["U"]
        self.fila = {int(u): i for i, u in enumerate(vec["usuarios"])}

    def permitidas(self, fraccion: float = config.STOCK) -> np.ndarray:
        """Las posiciones con stock: las únicas que puede devolver una búsqueda filtrada."""
        return np.flatnonzero(catalogo.en_stock(self.movies, fraccion))


def recomendador(esp: Espacio, idx, relleno: evaluar.Recomendador, permitidas=None) -> evaluar.Recomendador:
    def recomendar(usuario: int, vistos: set, k: int) -> list:
        if usuario not in esp.fila:
            return relleno(usuario, vistos, k)
        q = esp.U[esp.fila[usuario]][None, :]
        pos, _ = indices.buscar(idx, q, k + len(vistos), permitidas)
        lista = [int(esp.movies[p]) for p in pos[0] if p >= 0 and int(esp.movies[p]) not in vistos][:k]
        if len(lista) < k:
            lista += [m for m in relleno(usuario, vistos | set(lista), k - len(lista))]
        return lista

    return recomendar


def mostrar(modo: str, nom: str, tipo: str, usuario: int, k: int, solo_stock: bool) -> None:
    train, _ = partir.cargar(modo)
    esp = Espacio(torres.cargar_vectores(modo, nom))
    if usuario not in esp.fila:
        raise SystemExit(f"el usuario {usuario} no tiene vector: no tiene positivos en el entrenamiento")
    idx = indices.cargar(modo, nom, tipo)
    vistos = set(train.loc[train["userId"] == usuario, "movieId"].tolist())
    permitidas = esp.permitidas() if solo_stock else None
    r = recomendador(esp, idx, popular.recomendador(popular.conteo(train)), permitidas)
    titulos = pd.read_parquet(config.PARQUET / "peliculas.parquet").set_index("movieId")["titulo"]
    lista = r(usuario, vistos, k)
    filtro = "solo con stock" if solo_stock else "sin filtro"
    print(f"usuario {usuario}: {len(vistos)} vistas, índice {tipo}, {filtro}")
    for i, m in enumerate(lista, 1):
        print(f"{i:>3}. {m:>6}  {titulos.get(m, '?')}")
