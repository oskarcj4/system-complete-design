import random

from personas import datos


def grados(aristas):
    g = {}
    for a, b in aristas:
        g[a] = g.get(a, 0) + 1
        g[b] = g.get(b, 0) + 1
    return g


def test_sin_reconexion_es_un_anillo():
    aristas = datos.mundo_pequeno(10, 4, 0.0, random.Random(1))
    assert len(aristas) == 20
    assert set(grados(aristas).values()) == {4}


def test_la_reconexion_no_cambia_la_cantidad():
    aristas = datos.mundo_pequeno(100, 6, 0.5, random.Random(1))
    assert len(aristas) == 300
    assert all(a < b for a, b in aristas)


def test_los_famosos_tienen_grado_enorme():
    todas = datos.con_famosos({(0, 1)}, 50, 2, 30, random.Random(1))
    g = grados(todas)
    assert g[50] == 30 and g[51] == 30


def test_ocultar_no_deja_a_nadie_solo():
    aristas = sorted(datos.mundo_pequeno(50, 4, 0.2, random.Random(3)))
    visibles, ocultas = datos.ocultar(aristas, 0.1, random.Random(3))
    assert len(ocultas) == 10
    assert not set(visibles) & set(ocultas)
    assert sorted(visibles + ocultas) == aristas
    assert set(grados(visibles)) == set(grados(aristas))


def test_la_semilla_repite_el_resultado():
    aristas = sorted(datos.mundo_pequeno(50, 4, 0.2, random.Random(3)))
    assert datos.ocultar(aristas, 0.1, random.Random(5)) == datos.ocultar(
        aristas, 0.1, random.Random(5))
