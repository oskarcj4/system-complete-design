"""La API de «para ti»: una lista por usuario conocido y otra para quien llega con su historia, sin reentrenar."""
import time
from functools import lru_cache
from typing import Annotated

import numpy as np
import pandas as pd
from fastapi import Depends, FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

from reco import config, explicar, factores, partir, popular

app = FastAPI(title="reco: para ti")


class Datos:
    """Los factores, lo que vio cada usuario, los títulos y lo popular para quien no tiene fila en U."""

    def __init__(self, f: factores.Factores, vistos: dict, titulos: dict, populares: list, version: str):
        self.f, self.vistos, self.titulos = f, vistos, titulos
        self.populares, self.version = populares, version
        self.YtY = explicar.gram(f.V)

    def items(self, idx, p) -> list:
        return [{"movieId": int(self.f.items[i]), "titulo": self.titulos.get(int(self.f.items[i]), ""),
                 "puntaje": round(float(p[i]), 4)} for i in idx]

    def popular(self, excluir: set, k: int) -> list:
        lista = [m for m in self.populares if m not in excluir][:k]
        return [{"movieId": m, "titulo": self.titulos.get(m, ""), "puntaje": None} for m in lista]


@lru_cache(maxsize=1)
def datos() -> Datos:
    ruta = factores.ruta("por-usuario", config.MODELO_API)
    if not ruta.exists():
        raise HTTPException(status_code=503, detail=f"falta {ruta}: corre uv run reco entrenar")
    f = factores.cargar("por-usuario", config.MODELO_API)
    train, _ = partir.cargar("por-usuario")
    titulos = pd.read_parquet(config.PARQUET / "peliculas.parquet").set_index("movieId")["titulo"].to_dict()
    vistos = {int(u): set(g.tolist()) for u, g in train.groupby("userId")["movieId"]}
    populares = [int(i) for i in popular.conteo(train).index]
    return Datos(f, vistos, titulos, populares, f"{f.nombre}-{int(ruta.stat().st_mtime)}")


K = Annotated[int, Query(ge=1, le=50)]
Peso = Annotated[float, Query(ge=0.0, le=1.0)]


def respuesta(d: Datos, fuente: str, k: int, peso: float, t0: float, items: list, **extra) -> dict:
    return {"fuente": fuente, "modelo": d.f.nombre, "version": d.version, "k": k, "diversidad": peso,
            **extra, "ms": round(1000 * (time.perf_counter() - t0), 2), "items": items}


@app.get("/salud")
def salud(d: Annotated[Datos, Depends(datos)]) -> dict:
    return {"api": "ok", "modelo": d.f.nombre, "version": d.version}


@app.get("/v1/usuarios/{user_id}/para-ti")
def para_ti(user_id: int, d: Annotated[Datos, Depends(datos)], k: K = 10, diversidad: Peso = 0.0) -> dict:
    t0 = time.perf_counter()
    p = d.f.puntajes(user_id)
    if p is None:
        return respuesta(d, "popular", k, diversidad, t0, d.popular(set(), k), userId=user_id)
    idx = factores.elegir(p, d.f.indices(d.vistos.get(user_id, set())), d.f.V, k, diversidad)
    return respuesta(d, "modelo", k, diversidad, t0, d.items(idx, p), userId=user_id)


class Pedido(BaseModel):
    vistos: list[int] = Field(max_length=500)
    k: int = Field(default=10, ge=1, le=50)
    diversidad: float = Field(default=0.0, ge=0.0, le=1.0)


@app.post("/v1/para-ti")
def para_ti_nuevo(pedido: Pedido, d: Annotated[Datos, Depends(datos)]) -> dict:
    if d.f.nombre != "als":
        raise HTTPException(status_code=409, detail="el fold-in necesita ALS: BPR no tiene una fórmula cerrada")
    t0 = time.perf_counter()
    vistos = set(pedido.vistos)
    idx = d.f.indices(vistos)
    ignoradas = sorted(vistos - {int(m) for m in d.f.items[idx]})
    if len(idx) == 0:
        return respuesta(d, "popular", pedido.k, pedido.diversidad, t0, d.popular(vistos, pedido.k),
                         ignoradas=ignoradas)
    conf = np.full(len(idx), 1.0 + d.f.params["alpha"])
    p = d.f.V @ explicar.factor_de(d.f.V, idx, conf, d.f.params["regularizacion"], d.YtY)
    sel = factores.elegir(p, idx, d.f.V, pedido.k, pedido.diversidad)
    return respuesta(d, "fold-in", pedido.k, pedido.diversidad, t0, d.items(sel, p), ignoradas=ignoradas)
