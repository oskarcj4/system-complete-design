"""La API del ranker: arma los candidatos y sus features con la misma función que el lote, y los ordena."""
import time
from collections.abc import Callable
from datetime import datetime, timezone
from functools import lru_cache
from typing import Annotated

import numpy as np
import pandas as pd
from fastapi import Depends, FastAPI, HTTPException, Query

from reco import calibrar, config, features, partir, ranker

app = FastAPI(title="reco: ranking")


class Servicio:
    """Lo que la API necesita en memoria: el log de eventos, las películas y una forma de puntuar."""

    def __init__(self, eventos: pd.DataFrame, peliculas: pd.DataFrame, puntuar: Callable[[pd.DataFrame], np.ndarray],
                 probabilidad: Callable[[np.ndarray], np.ndarray] | None, tipo: str, zona: str):
        self.eventos, self.peliculas, self.puntuar = eventos, peliculas, puntuar
        self.probabilidad, self.tipo, self.zona = probabilidad, tipo, zona
        self.titulos = peliculas.set_index("movieId")["titulo"].to_dict()
        self.ahora = eventos["ts"].max() + pd.Timedelta(seconds=1)

    def filas(self, user_id: int, en: datetime) -> pd.DataFrame:
        q = pd.DataFrame({"qid": [0], "userId": [user_id], "t": [pd.Timestamp(en)]})
        return features.armar(self.eventos, self.peliculas, q, zona=self.zona)


@lru_cache(maxsize=1)
def servicio() -> Servicio:
    modo, tipo = "por-usuario", config.RANKER_API
    if tipo not in ranker.TIPOS:
        raise HTTPException(status_code=503, detail=f"RECO_RANKER tiene que ser uno de {ranker.TIPOS}")
    if not ranker.ruta(modo, tipo).exists():
        raise HTTPException(status_code=503, detail=f"falta {ranker.ruta(modo, tipo)}: corre uv run reco entrenar")
    b = ranker.cargar(modo, tipo)
    prob = None
    if tipo == "binario":
        curva = calibrar.cargar(modo)

        def prob(p):
            return calibrar.aplicar(curva, p)
    train, _ = partir.cargar(modo)
    peliculas = pd.read_parquet(config.PARQUET / "peliculas.parquet")
    return Servicio(train, peliculas, lambda f: ranker.puntuar(b, f), prob, tipo, config.ZONA)


Srv = Annotated[Servicio, Depends(servicio)]
K = Annotated[int, Query(ge=1, le=50)]


def a_utc(en: datetime | None, defecto: pd.Timestamp) -> pd.Timestamp:
    """Los ts guardados están en UTC sin zona: un instante con zona se pasa a UTC y se le quita."""
    if en is None:
        return defecto
    if en.tzinfo is not None:
        en = en.astimezone(timezone.utc).replace(tzinfo=None)
    return pd.Timestamp(en)


@app.get("/salud")
def salud(s: Srv) -> dict:
    return {"api": "ok", "ranker": s.tipo, "zona": s.zona, "eventos": len(s.eventos), "ahora": str(s.ahora)}


@app.get("/v1/usuarios/{user_id}/ranking")
def ranking(user_id: int, s: Srv, k: K = config.K_RANKING, en: datetime | None = None) -> dict:
    t0, t = time.perf_counter(), a_utc(en, s.ahora)
    filas = s.filas(user_id, t)
    if filas.empty:
        raise HTTPException(status_code=404, detail=f"sin candidatos antes de {t}")
    p = s.puntuar(filas)
    filas = filas.assign(puntaje=p, probabilidad=s.probabilidad(p) if s.probabilidad else np.nan)
    top = filas.sort_values(["puntaje", "pos_cand"], ascending=[False, True]).head(k)
    items = [{"movieId": int(r.movieId), "titulo": s.titulos.get(int(r.movieId), ""),
              "puntaje": round(float(r.puntaje), 4), "pos_cand": int(r.pos_cand),
              "probabilidad": None if np.isnan(r.probabilidad) else round(float(r.probabilidad), 4)}
             for r in top.itertuples()]
    return {"userId": user_id, "en": str(t), "ranker": s.tipo, "zona": s.zona,
            "historia": int(filas["n_usuario"].iloc[0]), "candidatos": len(filas),
            "ms": round(1000 * (time.perf_counter() - t0), 1), "items": items}
