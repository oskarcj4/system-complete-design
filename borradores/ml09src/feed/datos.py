"""Descarga MovieLens small y lo parte por tiempo en tres tramos: artefactos, ranker y tráfico."""
import csv
import hashlib
import io
import urllib.request
import zipfile

import pandas as pd

from feed import config


def descargar() -> None:
    """Baja el zip y su .md5 y solo lo descomprime si la suma coincide."""
    config.CRUDO.mkdir(parents=True, exist_ok=True)
    zip_bytes = urllib.request.urlopen(config.URL_ZIP, timeout=120).read()
    esperado = urllib.request.urlopen(config.URL_ZIP + ".md5", timeout=30).read().decode()
    real = hashlib.md5(zip_bytes).hexdigest()
    if real not in esperado:
        raise ValueError(f"la suma no coincide: {real} contra {esperado.strip()}")
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as z:
        for nombre in ("ratings.csv", "movies.csv"):
            (config.CRUDO / nombre).write_bytes(z.read(f"ml-latest-small/{nombre}"))
    print(f"listo en {config.CRUDO}")


def eventos() -> pd.DataFrame:
    """Los ratings como eventos, en orden de tiempo. El desempate por usuario e ítem lo hace repetible."""
    e = pd.read_csv(config.CRUDO / "ratings.csv")
    e = e.rename(columns={"userId": "user_id", "movieId": "movie_id", "timestamp": "ts"})
    return e.sort_values(["ts", "user_id", "movie_id"]).reset_index(drop=True)


def peliculas() -> dict[int, dict]:
    """Título y géneros de cada película. '(no genres listed)' queda como lista vacía."""
    salida = {}
    with open(config.CRUDO / "movies.csv", encoding="utf-8", newline="") as f:
        for fila in csv.DictReader(f):
            generos = [] if fila["genres"].startswith("(") else fila["genres"].split("|")
            salida[int(fila["movieId"])] = {"titulo": fila["title"], "generos": generos}
    return salida


def tramos(e: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Cortes globales por tiempo: ningún modelo ve algo posterior a lo que predice."""
    a, b = int(len(e) * config.CORTE_ARTEFACTOS), int(len(e) * config.CORTE_RANKER)
    return e.iloc[:a], e.iloc[a:b], e.iloc[b:]
