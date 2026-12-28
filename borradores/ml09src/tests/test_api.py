from fastapi.testclient import TestClient

from feed import api


class ProductorFalso:
    def __init__(self, pendientes=0):
        self.mensajes, self.pendientes = [], pendientes

    def produce(self, topico, key, value):
        self.mensajes.append((topico, key, value))

    def poll(self, t):
        return 0

    def flush(self, t=None):
        return self.pendientes


def test_parametros_invalidos_dan_422():
    api.app.dependency_overrides[api.servicio] = lambda: None
    c = TestClient(api.app)
    assert c.get("/v1/feed", params={"user_id": 0}).status_code == 422
    assert c.get("/v1/feed", params={"user_id": 1, "k": 51}).status_code == 422
    api.app.dependency_overrides.clear()


def test_evento_aceptado_y_broker_caido():
    bueno, malo = ProductorFalso(), ProductorFalso(pendientes=1)
    cuerpo = {"user_id": 1, "movie_id": 2, "rating": 4.0, "event_id": "z"}
    c = TestClient(api.app)
    api.app.dependency_overrides[api.productor] = lambda: bueno
    r = c.post("/v1/eventos", json=cuerpo)
    assert r.status_code == 202 and r.json() == {"event_id": "z"} and bueno.mensajes[0][1] == "1"
    api.app.dependency_overrides[api.productor] = lambda: malo
    assert c.post("/v1/eventos", json=cuerpo).status_code == 503
    api.app.dependency_overrides.clear()
