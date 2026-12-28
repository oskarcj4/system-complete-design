import numpy as np
import pytest

from bandits.contextual import LinUCB, ctr_real


def test_el_ctr_real_depende_del_contexto():
    drama = ctr_real(np.array([1.0, 0.0, 0.0]))
    accion = ctr_real(np.array([1.0, 1.0, 0.0]))
    assert drama == pytest.approx([0.040, 0.030, 0.050])
    assert accion == pytest.approx([0.040, 0.080, 0.030])
    assert int(np.argmax(drama)) == 2 and int(np.argmax(accion)) == 1


def test_un_paso_de_linucb_a_mano():
    p = LinUCB(brazos=1, d=2, alfa=1.0)
    x = np.array([1.0, 0.0])
    assert p.puntajes(x)[0] == pytest.approx(1.0)     # 0 + 1 * sqrt(1)
    p.aprender(0, x, 1)
    # A = diag(2, 1), theta = [0.5, 0], duda = sqrt(0.5)
    assert p.puntajes(x)[0] == pytest.approx(0.5 + 0.5**0.5)


def test_sherman_morrison_es_la_inversa():
    p = LinUCB(brazos=1, d=3)
    a = np.eye(3)
    for x in ([1.0, 0.0, 1.0], [1.0, 1.0, 0.0]):
        p.aprender(0, np.array(x), 0)
        a += np.outer(x, x)
    assert p.inversa[0] == pytest.approx(np.linalg.inv(a))


def test_el_piso_de_exploracion():
    p = LinUCB(brazos=4, d=2, epsilon=0.2)
    q = p.propensiones(np.array([1.0, 0.0]))
    assert q.sum() == pytest.approx(1.0)
    assert q.min() == pytest.approx(0.05)
    assert q.max() == pytest.approx(0.85)
