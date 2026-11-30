import numpy as np
import pytest
from fastapi.testclient import TestClient

from reco import api, factores


def datos_juguete() -> api.Datos:
    U = np.array([[1.0, 0.0], [0.0, 1.0]])
    V = np.array([[1.0, 0.0], [0.9, 0.1], [0.0, 1.0], [0.5, 0.5]])
    f = factores.Factores(U, V, [1, 2], [10, 20, 30, 40], {"alpha": 1.0, "regularizacion": 0.1}, "als")
    titulos = {10: "A", 20: "B", 30: "C", 40: "D"}
    return api.Datos(f, {1: {10}, 2: {30}}, titulos, [40, 10, 20, 30], "prueba")


@pytest.fixture
def cliente():
    api.app.dependency_overrides[api.datos] = datos_juguete
    yield TestClient(api.app)
    api.app.dependency_overrides.clear()


def ids(r):
    return [i["movieId"] for i in r["items"]]


def test_usuario_conocido_desde_el_modelo(cliente):
    r = cliente.get("/v1/usuarios/1/para-ti", params={"k": 2}).json()
    assert r["fuente"] == "modelo" and ids(r) == [20, 40]


def test_usuario_sin_fila_recibe_lo_popular(cliente):
    r = cliente.get("/v1/usuarios/99/para-ti", params={"k": 2}).json()
    assert r["fuente"] == "popular" and ids(r) == [40, 10]


def test_fold_in_con_una_pelicula_desconocida(cliente):
    r = cliente.post("/v1/para-ti", json={"vistos": [10, 999], "k": 2}).json()
    assert r["fuente"] == "fold-in" and ids(r) == [20, 40]
    assert r["ignoradas"] == [999]
    r = cliente.post("/v1/para-ti", json={"vistos": [999]}).json()
    assert r["fuente"] == "popular"


def test_parametros_fuera_de_rango_dan_422(cliente):
    assert cliente.get("/v1/usuarios/1/para-ti", params={"k": 0}).status_code == 422
    assert cliente.get("/v1/usuarios/1/para-ti", params={"diversidad": 2}).status_code == 422
    assert cliente.post("/v1/para-ti", json={"vistos": [10], "k": 51}).status_code == 422
