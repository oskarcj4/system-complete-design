import pytest

from bandits.bucle import examen, gini, simular


def test_el_examen_a_mano():
    assert examen(3) == pytest.approx([1.0, 0.6309, 0.5], abs=1e-4)


def test_gini_en_los_extremos():
    assert gini([5, 5, 5, 5]) == pytest.approx(0.0)
    assert gini([0, 0, 0, 4]) == pytest.approx(0.75)   # (n - 1) / n


def test_cada_sesion_muestra_cinco_items_distintos():
    for modo in ("clics", "explorar", "posicion"):
        r = simular(modo, semilla=0, dias=1, sesiones=100)
        assert r.impresiones.sum() == 500
        assert r.impresiones.max() <= 100


def test_modo_desconocido():
    with pytest.raises(ValueError):
        simular("nada", semilla=0)
