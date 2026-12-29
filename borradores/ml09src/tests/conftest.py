"""Juguetes: cuatro películas, un Redis falso en memoria y un ranker que puntúa con una suma."""
import json
import time

import fakeredis
import numpy as np
import pytest

from feed import candidatos, tienda
from feed.servicio import Servicio

PELICULAS = {
    10: {"titulo": "A", "generos": ["Drama"]},
    20: {"titulo": "B", "generos": ["Comedy"]},
    30: {"titulo": "C", "generos": ["Drama"]},
    40: {"titulo": "D", "generos": ["Horror"]},
}
VECINOS = {10: [[30, 0.8], [20, 0.2]]}


class RankerFalso:
    """Puntúa con la popularidad más el coseno de la fila. demora se cambia desde la prueba."""

    def __init__(self):
        self.modelos = {"v1": None}
        self.demora = 0.0

    def puntuar(self, filas, version):
        time.sleep(self.demora)
        return [f[0] + f[5] for f in filas]


@pytest.fixture
def ranker_falso():
    return RankerFalso()


@pytest.fixture
def server():
    return fakeredis.FakeServer()


@pytest.fixture
def redis_sync(server):
    r = fakeredis.FakeRedis(server=server, decode_responses=True)
    for m, n in {10: 3, 20: 2, 30: 1, 40: 5}.items():
        r.zadd("popular", {m: n})
        r.hset(f"i:{m}", mapping={"n": n, "suma": 4 * n, "positivos": n})
    for m, lista in VECINOS.items():
        r.set(f"vec:{m}", json.dumps(lista))
    tienda.aplicar_evento(r, {"event_id": "e1", "user_id": 1, "movie_id": 10, "rating": 5.0}, ["Drama"])
    return r


@pytest.fixture
def armar(server, redis_sync):
    """Devuelve una función que arma el servicio dentro del bucle de eventos de la prueba."""
    def _armar(rk=None, **kw):
        r = fakeredis.FakeAsyncRedis(server=server, decode_responses=True)
        vect = candidatos.Vectorial(np.array([10, 20, 30, 40]), np.eye(4, dtype=np.float32))
        respaldo = [(40, 5.0), (10, 3.0), (20, 2.0)]
        return Servicio(tienda.Tienda(r), vect, rk or RankerFalso(), PELICULAS, respaldo, **kw)
    return _armar
