import numpy as np
import pytest

from exp import cuped
from exp.asignacion import variante
from exp.estadistica import ingenua_y_se, razon_y_se, srm


def test_srm_del_modulo():
    # 2 500^2 / 997 500 * 2 = 12.53
    chi2, p = srm(1_000_000, 995_000)
    assert chi2 == pytest.approx(12.53, abs=0.01)
    assert p < 0.001


def test_cuped_quita_toda_la_varianza_si_la_historia_lo_explica():
    x = np.array([1.0, 2, 3, 4])
    y = 2 * x                      # theta = 2
    t = cuped.theta(y, x)
    assert t == pytest.approx(2)
    assert cuped.ajustar(y, x, t, x.mean()) == pytest.approx([5, 5, 5, 5])


def test_analizar_por_visita_promete_de_mas():
    suma, veces = np.array([4, 0]), np.array([4, 4])
    # resto = [2, -2], var = 8; 8 / (2 * 4^2) = 0.25; raíz = 0.5
    assert razon_y_se(suma, veces) == (0.5, pytest.approx(0.5))
    # sqrt(0.25 / 7) = 0.189
    assert ingenua_y_se(suma, veces)[1] == pytest.approx(0.189, abs=0.001)


def test_la_asignacion_es_estable_y_respeta_el_trafico():
    assert variante("ana", "exp-1", 1000) == variante("ana", "exp-1", 1000)
    assert variante("ana", "exp-1", 0) is None
    assert variante("ana", "exp-1", 1000) in ("control", "tratamiento")
