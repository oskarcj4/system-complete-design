import pytest

from personas import metricas


def test_recall_y_precision():
    assert metricas.recall([1, 2, 3], {2, 9}) == 0.5
    assert metricas.precision([1, 2, 3], {2, 9}, 10) == 0.1


def test_intervalo_de_valores_iguales():
    assert metricas.intervalo([0.5] * 20) == (0.5, 0.5)


def test_diferencia_pareada_constante():
    d, bajo, alto = metricas.diferencia([0.6, 0.8], [0.5, 0.7])
    assert d == pytest.approx(0.1)
    assert bajo == pytest.approx(0.1) and alto == pytest.approx(0.1)


def test_la_diferencia_exige_el_mismo_largo():
    with pytest.raises(ValueError):
        metricas.diferencia([1.0], [1.0, 2.0])
