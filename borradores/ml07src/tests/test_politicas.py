import numpy as np
import pytest

from bandits.politicas import UCB1, EpsilonGreedy, Thompson, crear


def cargar(politica, n, c):
    politica.n = np.array(n, dtype=float)
    politica.c = np.array(c, dtype=float)
    return politica


def test_ucb1_el_bono_a_mano():
    p = cargar(UCB1(2), [100, 900], [5, 45])
    bono = p.puntajes() - p.estimaciones()
    assert bono[0] == pytest.approx(0.3717, abs=1e-4)   # sqrt(2 ln 1000 / 100)
    assert bono[1] == pytest.approx(0.1239, abs=1e-4)
    assert p.elegir(np.random.default_rng(0)) == 0


def test_propensiones_de_epsilon():
    p = cargar(EpsilonGreedy(3), [10, 10, 10], [0, 3, 1])
    assert p.propensiones(None) == pytest.approx([0.1 / 3, 0.9 + 0.1 / 3, 0.1 / 3])


def test_codicioso_prueba_antes_de_decidir():
    p = crear("codicioso", 3)
    p.ver(0)
    assert p.elegir(None) == 0          # al brazo 0 le faltan 19 pruebas
    cargar(p, [20, 20, 20], [1, 4, 2])
    assert p.elegir(None) == 1


def test_thompson_estima_su_propension():
    p = cargar(Thompson(2), [1000, 1000], [900, 100])
    q = p.propensiones(np.random.default_rng(0), muestras=1000)
    assert q == pytest.approx([1001 / 1002, 1 / 1002])


def test_el_descuento_olvida():
    p = crear("thompson", 2, descuento=0.5)
    p.ver(0)
    p.ver(1)
    assert p.n.tolist() == [0.5, 1.0]


def test_nombre_desconocido():
    with pytest.raises(ValueError):
        crear("softmax", 3)
