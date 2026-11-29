import numpy as np
from scipy import sparse

from reco import factores

U = np.array([[1.0, 0.0], [0.0, 1.0]])
V = np.array([[1.0, 0.0], [0.9, 0.1], [0.0, 1.0], [0.5, 0.5]])


def juguete() -> factores.Factores:
    return factores.Factores(U, V, [1, 2], [10, 20, 30, 40], {"alpha": 1.0, "regularizacion": 0.1}, "als")


def relleno(usuario, vistos, k):
    return [m for m in [40, 10, 20, 30] if m not in vistos][:k]


def test_la_confianza_suma_uno_y_no_toca_la_matriz_original():
    m = sparse.csr_array(np.array([[1.0, 0.0], [0.0, 1.0]], dtype=np.float32))
    c = factores.confianza(m, 10.0)
    assert isinstance(c, sparse.csr_matrix)
    assert c.data.tolist() == [11.0, 11.0]
    assert m.data.tolist() == [1.0, 1.0]


def test_top_k_saca_los_excluidos_y_desempata_por_indice():
    assert factores.top_k(np.array([0.5, 0.9, 0.9, 0.1]), [1], 3).tolist() == [2, 0, 3]
    assert factores.top_k(np.array([0.9, 0.9]), [], 2).tolist() == [0, 1]
    assert factores.top_k(np.array([0.3, 0.2, 0.1]), [0, 1], 5).tolist() == [2]


def test_indices_ignora_las_peliculas_que_no_estaban():
    f = juguete()
    assert f.indices([40, 999, 10]).tolist() == [3, 0]
    assert f.puntajes(99) is None
    sin_positivos = factores.Factores(np.zeros((1, 2)), V, [5], [10, 20, 30, 40])
    assert sin_positivos.puntajes(5) is None


def test_el_recomendador_usa_los_factores_y_rellena_sin_repetir():
    r = factores.recomendador(juguete(), relleno)
    assert r(1, {10}, 2) == [20, 40]
    assert r(2, {30}, 2) == [40, 20]
    assert r(99, set(), 2) == [40, 10]
    assert r(1, {10}, 4) == [20, 40, 30]
