from fastapi.testclient import TestClient

from exp.api import crear_app


def test_una_compra_repetida_cuenta_una_vez(tmp_path):
    api = TestClient(crear_app(str(tmp_path / "e.db")))
    api.get("/experimentos/x/asignacion/ana")
    cuerpo = {"evento_id": "c-1", "usuario": "ana"}
    assert api.post("/experimentos/x/compras", json=cuerpo).json() == {
        "registrada": True}
    assert api.post("/experimentos/x/compras", json=cuerpo).json() == {
        "registrada": False}


def test_sin_usuarios_no_hay_resumen(tmp_path):
    api = TestClient(crear_app(str(tmp_path / "e.db")))
    assert api.get("/experimentos/x/resumen").status_code == 409


def test_el_resumen_pone_el_srm_antes_que_el_resultado(tmp_path):
    api = TestClient(crear_app(str(tmp_path / "e.db")))
    for i in range(200):
        api.get(f"/experimentos/x/asignacion/u{i}")
    r = api.get("/experimentos/x/resumen").json()
    assert sum(r["usuarios"].values()) == 200
    assert r["valido"] == (r["srm"]["p"] >= 0.001)
