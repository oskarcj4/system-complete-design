"""La API: sugerencias, bloqueos y rechazos. Solo en 127.0.0.1 y sin autenticación."""
from functools import lru_cache
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

from personas import servicio as modulo

app = FastAPI(title="Personas que quizás conozcas")
Metodo = Literal["comunes", "jaccard", "adamic_adar", "ppr"]


@lru_cache
def servicio() -> modulo.Servicio:
    return modulo.real()


class Otro(BaseModel):
    otro: int = Field(ge=0)


def distintos(persona: int, otro: int) -> None:
    if persona == otro:
        raise HTTPException(422, "no puedes bloquearte ni rechazarte a ti")


@app.get("/salud")
def salud() -> dict:
    return {"api": "ok"}


@app.get("/v1/usuarios/{persona}/sugerencias")
def sugerencias(persona: int, k: int = Query(10, ge=1, le=20),
                metodo: Metodo = "adamic_adar",
                s: modulo.Servicio = Depends(servicio)) -> dict:
    items = s.sugerencias(persona, k, metodo)
    return {"persona": persona, "metodo": metodo, "devueltos": len(items), "items": items}


@app.post("/v1/usuarios/{persona}/bloqueos", status_code=201)
def bloquear(persona: int, cuerpo: Otro,
             s: modulo.Servicio = Depends(servicio)) -> dict:
    distintos(persona, cuerpo.otro)
    s.bloquear(persona, cuerpo.otro)
    return {"bloqueado": cuerpo.otro}


@app.post("/v1/usuarios/{persona}/rechazos", status_code=201)
def rechazar(persona: int, cuerpo: Otro,
             s: modulo.Servicio = Depends(servicio)) -> dict:
    distintos(persona, cuerpo.otro)
    s.rechazar(persona, cuerpo.otro)
    return {"rechazado": cuerpo.otro}
