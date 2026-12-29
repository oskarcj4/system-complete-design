import numpy as np

from feed import candidatos, reranking


def test_item_item_suma_los_cosenos():
    vecinos = {1: [[3, 0.5], [4, 0.4]], 2: [[4, 0.3]]}
    assert candidatos.por_item([1, 2], vecinos) == {4: 0.7, 3: 0.5}


def test_vectorial_ordena_por_coseno():
    v = np.array([[1, 0], [0.6, 0.8], [0, 1]], dtype=np.float32)
    b = candidatos.Vectorial(np.array([7, 8, 9]), v).buscar([7], n=2)
    assert set(b) == {7, 8} and abs(b[8] - 0.6) < 1e-6


def test_vectorial_sin_historia_no_devuelve_nada():
    assert candidatos.Vectorial(np.array([7]), np.ones((1, 2), dtype=np.float32)).buscar([]) == {}


def test_mezclar_conserva_las_fuentes_y_quitar_filtra():
    m = candidatos.mezclar({"popular": {1: 5.0, 2: 3.0}, "item_item": {2: 0.4}})
    assert m[2] == {"popular": 3.0, "item_item": 0.4}
    assert list(candidatos.quitar(m, {1}, set())) == [2]
    assert candidatos.quitar(m, {1}, {2}) == {}


def test_jaccard():
    assert reranking.jaccard(["a", "b"], ["b", "c"]) == 1 / 3
    assert reranking.jaccard([], []) == 0.0


def test_mmr_baja_al_que_repite_genero():
    items = [(1, 1.0), (2, 0.9), (3, 0.5), (4, 0.0)]
    generos = {1: ["Drama"], 2: ["Drama"], 3: ["Comedy"], 4: ["Horror"]}
    # 2: 0.7 * 0.9 - 0.3 = 0.33; 3: 0.7 * 0.5 - 0 = 0.35
    assert reranking.mmr(items, generos, 3) == [1, 3, 2]
    assert reranking.mmr(items, generos, 3, lam=1.0) == [1, 2, 3]
