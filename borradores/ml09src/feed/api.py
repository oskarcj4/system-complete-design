"""La API: GET del feed, POST de eventos y el estado del servicio."""
import asyncio
import uuid
from contextlib import asynccontextmanager
from typing import Annotated

import redis.asyncio
from fastapi import Depends, FastAPI, HTTPException, Query, Request
from pydantic import BaseModel, Field
from redis.asyncio.retry import Retry
from redis.backoff import NoBackoff

from feed import candidatos, cargar, config, datos, eventos, observa, offline, ranker, tienda
from feed.servicio import Servicio


@asynccontextmanager
async def ciclo(app: FastAPI):
    """Todo lo pesado se carga al arrancar, no en la primera request."""
    proveedor = observa.configurar()
    r = redis.asyncio.Redis.from_url(config.REDIS_URL, decode_responses=True,
                                     socket_connect_timeout=0.05, socket_timeout=0.1, retry=Retry(NoBackoff(), 0))
    ids, v = offline.cargar_vectores()
    app.state.servicio = Servicio(tienda.Tienda(r), candidatos.Vectorial(ids, v), ranker.Ranker.cargar(),
                                  datos.peliculas(), cargar.respaldo())
    app.state.productor = eventos.productor()
    yield
    app.state.productor.flush(3)
    await r.aclose()
    proveedor.shutdown()


app = FastAPI(title="feed", lifespan=ciclo)


def servicio(request: Request) -> Servicio:
    return request.app.state.servicio


def productor(request: Request):
    return request.app.state.productor


Srv = Annotated[Servicio, Depends(servicio)]


class Evento(BaseModel):
    user_id: int = Field(ge=1)
    movie_id: int = Field(ge=1)
    rating: float = Field(ge=0.5, le=5.0)
    event_id: str | None = Field(default=None, min_length=1, max_length=64)


@app.get("/v1/feed")
async def feed(s: Srv, user_id: Annotated[int, Query(ge=1)], k: Annotated[int, Query(ge=1, le=50)] = 10) -> dict:
    return await s.feed(user_id, k)


@app.post("/v1/eventos", status_code=202)
async def evento(ev: Evento, p=Depends(productor)) -> dict:
    cuerpo = ev.model_dump() | {"event_id": ev.event_id or str(uuid.uuid4())}

    def enviar() -> int:
        eventos.publicar(p, cuerpo)
        return p.flush(2.0)   # cuántos mensajes quedan sin confirmar

    try:
        pendientes = await asyncio.to_thread(enviar)
    except BufferError:
        pendientes = 1
    if pendientes:
        raise HTTPException(status_code=503, detail="el broker no confirmó el evento: reintenta con el mismo event_id")
    return {"event_id": cuerpo["event_id"]}


@app.get("/salud")
async def salud(s: Srv) -> dict:
    return {"api": "ok", "modelos": sorted(s.rk.modelos), "canary_pct": s.canary_pct,
            "corte_abierto": s.corte.abierto(), "contadores": dict(sorted(s.contadores.items()))}
