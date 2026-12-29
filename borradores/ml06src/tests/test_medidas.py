import math

import pytest

from personas import medidas

# El ejemplo de M48: Ana (1) y Luis (2) comparten a Carla (3, con 3 amigos)
# y a Diego (4, con 50).
AMIGOS_ANA = {3, 4}
VECINOS = {3: {1, 2, 9}, 4: {1, 2}}
GRADOS = {3: 3, 4: 50}


def test_el_ejemplo_de_m48():
    total = medidas.puntuar(1, AMIGOS_ANA, VECINOS, GRADOS)
    comunes, aa = total[2]
    assert comunes == 2
    assert aa == pytest.approx(1 / math.log(3) + 1 / math.log(50))
    assert aa == pytest.approx(1.166, abs=0.001)


def test_no_sugiere_a_si_misma_ni_a_sus_amigos():
    total = medidas.puntuar(1, {3, 4}, {3: {1, 4, 9}, 4: {1, 3}}, GRADOS)
    assert set(total) == {9}


def test_jaccard_a_mano():
    assert medidas.jaccard(2, 2, 3) == pytest.approx(2 / 3)
    assert medidas.jaccard(0, 0, 0) == 0.0


def test_ordenar_desempata_por_id():
    assert medidas.ordenar({7: 1.0, 5: 1.0, 6: 2.0}, 2) == [6, 5]
