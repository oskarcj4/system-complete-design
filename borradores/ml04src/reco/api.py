"""La API de candidatos: el vector de la persona contra el índice, y películas nuevas que entran sin reconstruirlo."""
import threading
import time
from collections.abc import Callable
from functools import lru_cache
from typing import Annotated

import numpy as np
import pandas as pd
import torch
from fastapi import Depends, FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

from reco import catalogo, config, indices, partir, popular, recuperar, texto, torres

app = FastAPI(title="reco: candidatos")


class Servicio:
    """El índice, lo que vio cada persona y la torre de ítems para lo nuevo. El candado cuida el índice."""

    def __init__(self, esp: recuperar.Espacio, idx, vistos: dict, titulos: dict, populares: list,
                 vectorizar: Callable[[str, list], np.ndarray], generos: set, version: str):
        self.esp, self.idx, self.vistos, self.titulos = esp, idx, vistos, titulos
        self.populares, self.vectorizar, self.generos, self.version = populares, vectorizar, generos, version
        self.movies = list(int(m) for m in esp.movies)
        self.stock = catalogo.en_stock(self.movies).tolist()
        self.candado = threading.Lock()

    def permitidas(self) -> np.ndarray:
        return np.flatnonzero(self.stock)

    def item(self, pos: int, puntaje) -> dict:
        m = self.movies[pos]
        return {"movieId": m, "titulo": self.titulos.get(m, ""), "puntaje": round(float(puntaje), 4),
                "en_stock": bool(self.stock[pos])}

    def popular(self, excluir: set, k: int) -> list:
        lista = [m for m in self.populares if m not in excluir][:k]
        return [{"movieId": m, "titulo": self.titulos.get(m, ""), "puntaje": None, "en_stock": None} for m in lista]


@lru_cache(maxsize=1)
def servicio() -> Servicio:
    modo, nom = "por-usuario", config.MODELO_API
    if not torres.ruta(modo, nom, "pt").exists():
        raise HTTPException(status_code=503, detail=f"falta {torres.ruta(modo, nom, 'pt')}: corre uv run reco entrenar")
    modelo, meta = torres.cargar_modelo(modo, nom)
    esp = recuperar.Espacio(torres.cargar_vectores(modo, nom))
    idx = indices.cargar(modo, nom, config.INDICE_API)
    train, _ = partir.cargar(modo)
    titulos = pd.read_parquet(config.PARQUET / "peliculas.parquet").set_index("movieId")["titulo"].to_dict()
    vistos = {int(u): set(g.tolist()) for u, g in train.groupby("userId")["movieId"]}
    populares = [int(i) for i in popular.conteo(train).index]
    columna = {g: j for j, g in enumerate(meta["generos"])}

    @torch.no_grad()
    def vectorizar(titulo: str, generos: list) -> np.ndarray:
        g = torch.zeros((1, len(columna)))
        for nombre in generos:
            g[0, columna[nombre]] = 1.0 / len(generos)
        txt = torch.from_numpy(texto.embeber([texto.frase(titulo, generos)])) if meta["texto"] else None
        return modelo.torre_item(torch.zeros(1, dtype=torch.long), g, txt).numpy()

    return Servicio(esp, idx, vistos, titulos, populares, vectorizar, set(columna), f"{nom}-{config.INDICE_API}")


Srv = Annotated[Servicio, Depends(servicio)]
K = Annotated[int, Query(ge=1, le=500)]


@app.get("/salud")
def salud(s: Srv) -> dict:
    return {"api": "ok", "version": s.version, "vectores": s.idx.ntotal}


@app.get("/v1/usuarios/{user_id}/candidatos")
def candidatos(user_id: int, s: Srv, k: K = config.K, solo_stock: bool = False) -> dict:
    t0, vistos = time.perf_counter(), s.vistos.get(user_id, set())
    if user_id not in s.esp.fila:
        items, fuente = s.popular(vistos, k), "popular"
    else:
        q = s.esp.U[s.esp.fila[user_id]][None, :]
        with s.candado:
            pos, punt = indices.buscar(s.idx, q, k + len(vistos), s.permitidas() if solo_stock else None)
        items = [s.item(p, x) for p, x in zip(pos[0], punt[0]) if p >= 0 and s.movies[p] not in vistos][:k]
        fuente = "indice"
    return {"fuente": fuente, "version": s.version, "k": k, "solo_stock": solo_stock, "devueltos": len(items),
            "ms": round(1000 * (time.perf_counter() - t0), 2), "items": items}


class Nueva(BaseModel):
    movieId: int = Field(gt=0)
    titulo: str = Field(min_length=1, max_length=200)
    generos: list[str] = Field(min_length=1, max_length=10)
    en_stock: bool = True


@app.post("/v1/peliculas", status_code=201)
def agregar(n: Nueva, s: Srv) -> dict:
    desconocidos = sorted(set(n.generos) - s.generos)
    if desconocidos:
        raise HTTPException(status_code=422, detail=f"géneros que el modelo no conoce: {desconocidos}")
    v = np.ascontiguousarray(s.vectorizar(n.titulo, n.generos), dtype=np.float32)
    with s.candado:
        if n.movieId in s.movies:
            raise HTTPException(status_code=409, detail=f"la película {n.movieId} ya está en el índice")
        s.idx.add(v)
        s.movies.append(n.movieId)
        s.stock.append(n.en_stock)
        s.titulos[n.movieId] = n.titulo
        total = s.idx.ntotal
    return {"movieId": n.movieId, "posicion": total - 1, "vectores": total}
