import pytest
from fastapi.testclient import TestClient

from reco import api, features


@pytest.fixture
def servicio(eventos, peliculas) -> api.Servicio:
    return api.Servicio(eventos, peliculas, lambda f: f["afinidad"].to_numpy(), None, "prueba", "UTC")


@pytest.fixture
def cliente(servicio):
    api.app.dependency_overrides[api.servicio] = lambda: servicio
    yield TestClient(api.app)
    api.app.dependency_overrides.clear()


def ids(r):
    return [i["movieId"] for i in r["items"]]


def test_ranking_en_un_instante(cliente):
    r = cliente.get("/v1/usuarios/1/ranking", params={"en": "2018-01-10T00:00:00"}).json()
    assert ids(r) == [3] and r["historia"] == 2 and r["items"][0]["probabilidad"] is None
    # el mismo instante, escrito con la hora de Ciudad de México
    r2 = cliente.get("/v1/usuarios/1/ranking", params={"en": "2018-01-09T18:00:00-06:00"}).json()
    assert r2["en"] == r["en"] == "2018-01-10 00:00:00"


def test_misma_definicion_que_el_lote(servicio, eventos, peliculas, consultas):
    lote = features.armar(eventos, peliculas, consultas)
    for qid, u, t in consultas.itertuples(index=False):
        en_api = servicio.filas(u, t)[features.FEATURES].reset_index(drop=True)
        en_lote = lote[lote["qid"] == qid][features.FEATURES].reset_index(drop=True)
        assert en_api.equals(en_lote), (u, t)


def test_sin_historia_y_sin_candidatos(cliente):
    r = cliente.get("/v1/usuarios/4/ranking", params={"en": "2018-01-10T00:00:00", "k": 1}).json()
    assert ids(r) == [1] and r["historia"] == 0
    assert cliente.get("/v1/usuarios/4/ranking", params={"en": "2017-12-31T00:00:00"}).status_code == 404


def test_k_fuera_de_rango_da_422(cliente):
    assert cliente.get("/v1/usuarios/1/ranking", params={"k": 0}).status_code == 422
    assert cliente.get("/v1/usuarios/1/ranking", params={"k": 51}).status_code == 422
