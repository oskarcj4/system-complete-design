import pytest
from fastapi.testclient import TestClient

from personas import api, reglas, servicio


class FuenteDeJuguete:
    """Ana es 1, Luis es 2, Carla 3 y Diego 4."""

    AMIGOS = {1: {3, 4}, 2: {3, 4}, 3: {1, 2}, 4: {1, 2}, 5: {6}}

    def candidatos(self, persona, metodo, n):
        return [2, 5][:n] if persona == 1 else []

    def amigos(self, persona):
        return set(self.AMIGOS.get(persona, set()))


@pytest.fixture
def almacen():
    return reglas.MemoriaReglas()


@pytest.fixture
def cliente(almacen):
    s = servicio.Servicio(FuenteDeJuguete(), almacen)
    api.app.dependency_overrides[api.servicio] = lambda: s
    yield TestClient(api.app)
    api.app.dependency_overrides.clear()


def pedir(cliente, persona=1):
    return cliente.get(f"/v1/usuarios/{persona}/sugerencias").json()["items"]


def test_sugiere_con_los_amigos_en_comun(cliente):
    assert pedir(cliente) == [{"id": 2, "en_comun": [3, 4]}, {"id": 5, "en_comun": []}]


def test_una_lista_privada_no_se_nombra(cliente, almacen):
    almacen.ocultar_lista(3)
    assert pedir(cliente)[0] == {"id": 2, "en_comun": [4]}


def test_un_bloqueo_por_la_api(cliente):
    r = cliente.post("/v1/usuarios/2/bloqueos", json={"otro": 1})
    assert r.status_code == 201
    assert [i["id"] for i in pedir(cliente)] == [5]


def test_parametros_invalidos(cliente):
    assert cliente.get("/v1/usuarios/1/sugerencias?k=21").status_code == 422
    assert cliente.get("/v1/usuarios/1/sugerencias?metodo=magia").status_code == 422
    assert cliente.post("/v1/usuarios/1/rechazos", json={"otro": 1}).status_code == 422
