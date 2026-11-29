"""Opcional: un vector de texto por película, calculado con un modelo de embeddings local en Ollama."""
import json
import urllib.request

import numpy as np
import pandas as pd

from reco import config

RUTA = config.TEXTO / "peliculas.npz"
PREFIJO = "search_document: "


def frase(titulo: str, generos: list) -> str:
    return f"{PREFIJO}{titulo}. Géneros: {', '.join(generos) if len(generos) else 'sin género'}."


def embeber(frases: list[str]) -> np.ndarray:
    cuerpo = json.dumps({"model": config.MODELO_TEXTO, "input": frases}).encode()
    pedido = urllib.request.Request(f"{config.OLLAMA}/api/embed", data=cuerpo,
                                    headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(pedido, timeout=120) as r:
        return np.array(json.load(r)["embeddings"], dtype=np.float32)


def calcular(lote: int = 64) -> None:
    pel = pd.read_parquet(config.PARQUET / "peliculas.parquet").sort_values("movieId")
    frases = [frase(t, list(g)) for t, g in zip(pel["titulo"], pel["generos"])]
    partes = []
    for i in range(0, len(frases), lote):
        partes.append(embeber(frases[i:i + lote]))
        print(f"\r{min(i + lote, len(frases))} de {len(frases)}", end="", flush=True)
    V = np.vstack(partes)
    config.TEXTO.mkdir(parents=True, exist_ok=True)
    np.savez(RUTA, peliculas=pel["movieId"].to_numpy(), V=V)
    print(f"\n{V.shape[0]} vectores de {V.shape[1]} números en {RUTA}")


def cargar():
    """Devuelve una función: ids de películas -> sus vectores de texto, en ese orden."""
    if not RUTA.exists():
        raise SystemExit(f"falta {RUTA}: corre antes uv run reco texto (necesita Ollama con {config.MODELO_TEXTO})")
    with np.load(RUTA) as z:
        fila = {int(m): i for i, m in enumerate(z["peliculas"])}
        V = z["V"]

    def de(movie_ids, relleno: bool = False) -> np.ndarray:
        out = np.zeros((len(movie_ids), V.shape[1]), dtype=np.float32)
        for i, m in enumerate(movie_ids):
            if int(m) in fila:
                out[i] = V[fila[int(m)]]
        return np.vstack([np.zeros((1, V.shape[1]), np.float32), out]) if relleno else out

    return de
