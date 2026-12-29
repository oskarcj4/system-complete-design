"""Asignar, registrar y resumir un experimento."""
import os
from dataclasses import asdict

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from exp import almacen
from exp.asignacion import variante
from exp.estadistica import UMBRAL_SRM, comparar, srm


class Compra(BaseModel):
    evento_id: str
    usuario: str


def crear_app(ruta: str, trafico: int = 1000) -> FastAPI:
    app = FastAPI(title="ML08: experimentos")
    con = almacen.abrir(ruta)

    @app.get("/salud")
    def salud() -> dict:
        return {"ok": True}

    @app.get("/experimentos/{experimento}/asignacion/{usuario}")
    def asignacion(experimento: str, usuario: str) -> dict:
        v = variante(usuario, experimento, trafico)
        if v is not None:
            almacen.exponer(con, experimento, usuario, v)
        return {"usuario": usuario, "variante": v}

    @app.post("/experimentos/{experimento}/compras", status_code=201)
    def compra(experimento: str, c: Compra) -> dict:
        nueva = almacen.comprar(con, c.evento_id, experimento, c.usuario)
        return {"registrada": nueva}

    @app.get("/experimentos/{experimento}/resumen")
    def resumen(experimento: str) -> dict:
        c = almacen.por_usuario(con, experimento, "control")
        t = almacen.por_usuario(con, experimento, "tratamiento")
        if len(c) < 2 or len(t) < 2:
            raise HTTPException(409, "faltan usuarios en algún grupo")
        chi2, p = srm(len(c), len(t))
        base = {"usuarios": {"control": len(c), "tratamiento": len(t)},
                "srm": {"chi2": chi2, "p": p}}
        if p < UMBRAL_SRM:
            # Con el reparto roto no se muestra ningún resultado.
            return base | {"valido": False, "resultado": None}
        return base | {"valido": True, "resultado": asdict(comparar(c, t))}

    return app


def app() -> FastAPI:
    return crear_app(os.environ.get("EXP_DB", "experimentos.db"))
