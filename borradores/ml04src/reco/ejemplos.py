"""Los ejemplos de entrenamiento: la historia de una persona hasta un positivo, y ese positivo."""
import numpy as np
import pandas as pd

from reco import config


def rellenar(numeros: list, largo: int) -> list:
    """Los últimos `largo` números, con ceros a la izquierda si faltan."""
    ultimos = numeros[-largo:] if largo else []
    return [0] * (largo - len(ultimos)) + ultimos


def positivos(train: pd.DataFrame, umbral: float = config.UMBRAL_POSITIVO) -> pd.DataFrame:
    pos = train[train["rating"] >= umbral]
    return pos.sort_values(["userId", "ts", "movieId"], kind="stable")


def pares(pos: pd.DataFrame, idx: dict, largo: int) -> tuple[np.ndarray, np.ndarray]:
    """Para cada positivo salvo el primero de cada persona: lo que vio antes y lo que eligió."""
    historias, objetivos = [], []
    for _, g in pos.groupby("userId", sort=True):
        numeros = [idx[int(m)] for m in g["movieId"]]
        for t in range(1, len(numeros)):
            historias.append(rellenar(numeros[:t], largo))
            objetivos.append(numeros[t])
    return np.array(historias, dtype=np.int64).reshape(-1, largo), np.array(objetivos, dtype=np.int64)


def historias_actuales(pos: pd.DataFrame, idx: dict, largo: int) -> tuple[list, np.ndarray]:
    """La historia con la que se pide la lista de cada persona: sus últimos positivos del entrenamiento."""
    usuarios, filas = [], []
    for u, g in pos.groupby("userId", sort=True):
        usuarios.append(int(u))
        filas.append(rellenar([idx[int(m)] for m in g["movieId"]], largo))
    return usuarios, np.array(filas, dtype=np.int64).reshape(-1, largo)
