import pytest

from bandits import registro


def fila(brazo, propension, clic):
    return dict(zip(registro.CAMPOS, (0, "prueba", 0, [1.0], brazo, propension, clic)))


# Cuatro decisiones: el brazo 0 salió tres veces con propensión 0.75 y el 1, una con 0.25.
LOG = [fila(0, 0.75, 1), fila(0, 0.75, 0), fila(0, 0.75, 0), fila(1, 0.25, 1)]


def test_ips_a_mano():
    assert registro.ips(LOG, 0) == pytest.approx((1 / 0.75) / 4)   # 0.3333
    assert registro.ips(LOG, 1) == pytest.approx((1 / 0.25) / 4)   # 1.0
    assert registro.ingenuo(LOG, 0) == pytest.approx(1 / 3)


def test_validar():
    assert registro.validar(LOG) == []
    rota = {k: v for k, v in LOG[0].items() if k != "propension"}
    assert registro.validar([rota]) == ["fila 0: faltan propension"]
    assert "fuera de (0, 1]" in registro.validar([fila(0, 0.0, 1)])[0]


def test_ida_y_vuelta(tmp_path):
    ruta = registro.registrar(tmp_path / "log.jsonl", n=20, semilla=0, epsilon=0.3)
    filas = registro.leer(ruta)
    assert len(filas) == 20
    assert registro.validar(filas) == []
    for f in filas:                       # 0.3 / 3, o eso más 0.7
        assert f["propension"] in (pytest.approx(0.1), pytest.approx(0.8))
