import math

import numpy as np
import pytest
from sklearn.isotonic import IsotonicRegression

from reco import calibrar


def test_ece_cero_si_lo_predicho_es_lo_observado():
    assert calibrar.ece([0.25] * 4, [1, 0, 0, 0]) == 0.0
    # dos cubetas: 0.1 contra 0 en la de 0.1 a 0.2, y 0.9 contra 1 en la de 0.9 a 1
    assert calibrar.ece([0.1, 0.1, 0.9, 0.9], [0, 0, 1, 1]) == pytest.approx(0.1)


def test_log_loss_de_una_moneda():
    assert calibrar.log_loss([0.5, 0.5], [1, 0]) == pytest.approx(math.log(2))
    assert calibrar.log_loss([1.0], [0]) < 40  # el recorte evita el infinito


def test_la_curva_guardada_reproduce_a_sklearn():
    rng = np.random.default_rng(0)
    p = rng.random(500)
    y = (rng.random(500) < p**2).astype(float)
    curva = calibrar.ajustar(p, y)
    iso = IsotonicRegression(y_min=0.0, y_max=1.0, out_of_bounds="clip").fit(p, y)
    rejilla = np.linspace(-0.1, 1.1, 121)
    assert np.allclose(calibrar.aplicar(curva, rejilla), iso.predict(rejilla))
    assert np.all(np.diff(curva["y"]) >= 0)


def test_fiabilidad_reparte_todas_las_filas():
    t = calibrar.fiabilidad([0.05, 0.15, 0.15, 0.95], [0, 0, 1, 1])
    assert t["filas"].sum() == 4
    assert t.loc["0.1-0.2", "observado"] == pytest.approx(0.5)
