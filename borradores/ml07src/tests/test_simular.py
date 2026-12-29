from collections import defaultdict

import numpy as np
import pytest

from bandits.entorno import Entorno
from bandits.politicas import crear
from bandits.simular import correr, programar


def test_arrepentimiento_a_mano():
    e = Entorno((0.04, 0.05, 0.065), n=3, semilla=0)
    assert e.arrepentimiento(0, 0) == pytest.approx(0.025)
    assert e.arrepentimiento(0, 2) == 0.0


def test_el_ctr_cambia_desde_la_impresion_indicada():
    e = Entorno((0.0, 1.0), n=4, semilla=0, cambio=(2, (1.0, 0.0)))
    assert [e.clic(t, 0) for t in range(4)] == [0, 0, 1, 1]


def test_misma_semilla_mismo_resultado():
    e = Entorno((0.04, 0.05), n=200, semilla=3)
    a = correr(crear("thompson", 2), e, semilla=3)
    b = correr(crear("thompson", 2), e, semilla=3)
    assert a.jugadas.tolist() == b.jugadas.tolist()
    assert a.jugadas.sum() == 200


def test_la_curva_solo_sube():
    e = Entorno((0.04, 0.05), n=100, semilla=1)
    curva = correr(crear("azar", 2), e, semilla=1).curva
    assert np.all(np.diff(curva) >= 0)


@pytest.mark.parametrize("modo, donde", [
    ("esperar", {15: ["ver", "clic"]}),
    ("contar_ya", {10: ["ver"], 11: ["clic"]}),
    ("al_llegar", {11: ["ver", "clic"]}),
])
def test_cuando_se_entera_de_un_clic(modo, donde):
    class UnoSiempre:                    # el clic tarda exactamente 1
        def integers(self, a, b):
            return 1

    cola = defaultdict(list)
    programar(cola, 10, 0, 1, 5, modo, UnoSiempre())
    assert {t: [que for que, _ in s] for t, s in cola.items()} == donde


def test_modo_desconocido():
    e = Entorno((0.5,), n=1, semilla=0)
    with pytest.raises(ValueError):
        correr(crear("azar", 1), e, semilla=0, modo="nunca")
