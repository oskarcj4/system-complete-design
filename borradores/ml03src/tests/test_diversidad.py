import numpy as np
import pytest

from reco import diversidad

V = np.array([[1.0, 0.0], [1.0, 0.0], [0.0, 1.0]])


def test_sin_peso_mmr_respeta_el_orden_de_relevancia():
    assert diversidad.mmr([0, 1, 2], [1.0, 0.9, 0.1], V, 2, 0.0).tolist() == [0, 1]


def test_con_peso_mmr_salta_a_la_que_no_se_parece():
    assert diversidad.mmr([0, 1, 2], [1.0, 0.9, 0.1], V, 2, 0.5).tolist() == [0, 2]


def test_diversidad_de_generos_del_ejemplo():
    generos = {1: ["Acción", "Drama"], 2: ["Acción"], 3: ["Comedia"]}
    assert diversidad.de_generos([1, 2, 3], generos) == pytest.approx(5 / 6)
    assert diversidad.de_generos([1], generos) == 0.0
