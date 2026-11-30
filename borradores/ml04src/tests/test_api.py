import numpy as np
import pytest
from fastapi.testclient import TestClient

from reco import api, indices, recuperar

VEC = {"usuarios": np.array([1, 2]), "U": np.array([[1.0, 0.0], [0.0, 1.0]], dtype=np.float32),
       "peliculas": np.array([10, 20, 30, 40]), "en_train": np.ones(4, dtype=bool),
       "V": np.array([[1.0, 0.0], [0.9, 0.1], [0.0, 1.0], [0.5, 0.5]], dtype=np.float32)}


def servicio_juguete() -> api.Servicio:
    esp = recuperar.Espacio(VEC)
    s = api.Servicio(esp, indices.construir("exacta", esp.V)[0], {1: {10}, 2: {30}},
                     {10: "A", 20: "B", 30: "C", 40: "D"}, [40, 10, 20, 30],
                     lambda titulo, generos: np.array([[0.95, 0.0]]), {"Comedy", "Drama"}, "prueba")
    s.stock = [True, False, True, True]
    return s


@pytest.fixture
def cliente():
    s = servicio_juguete()
    api.app.dependency_overrides[api.servicio] = lambda: s
    yield TestClient(api.app)
    api.app.dependency_overrides.clear()


def ids(r):
    return [i["movieId"] for i in r["items"]]


def test_candidatos_sin_lo_visto(cliente):
    r = cliente.get("/v1/usuarios/1/candidatos", params={"k": 2}).json()
    assert r["fuente"] == "indice" and ids(r) == [20, 40]


def test_solo_stock_y_usuario_sin_vector(cliente):
    assert ids(cliente.get("/v1/usuarios/1/candidatos", params={"k": 2, "solo_stock": True}).json()) == [40, 30]
    r = cliente.get("/v1/usuarios/99/candidatos", params={"k": 2}).json()
    assert r["fuente"] == "popular" and ids(r) == [40, 10]


def test_pelicula_nueva_entra_sin_reconstruir(cliente):
    nueva = {"movieId": 50, "titulo": "E", "generos": ["Drama"]}
    r = cliente.post("/v1/peliculas", json=nueva)
    assert r.status_code == 201 and r.json()["vectores"] == 5
    assert ids(cliente.get("/v1/usuarios/1/candidatos", params={"k": 1}).json()) == [50]
    assert cliente.post("/v1/peliculas", json=nueva).status_code == 409
    otra = {"movieId": 60, "titulo": "F", "generos": ["Western"]}
    assert cliente.post("/v1/peliculas", json=otra).status_code == 422


def test_parametros_fuera_de_rango_dan_422(cliente):
    assert cliente.get("/v1/usuarios/1/candidatos", params={"k": 0}).status_code == 422
    assert cliente.get("/v1/usuarios/1/candidatos", params={"k": 501}).status_code == 422
