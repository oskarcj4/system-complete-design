import numpy as np
import pytest

from reco import indices

V = np.array([[1.0, 0.0], [0.9, 0.1], [0.0, 1.0], [0.5, 0.5]])


def test_exacta_ordena_por_producto_interno():
    idx, _ = indices.construir("exacta", V)
    pos, punt = indices.buscar(idx, np.array([[1.0, 0.0]]), 3)
    assert pos.tolist() == [[0, 1, 3]]
    assert punt[0].tolist() == pytest.approx([1.0, 0.9, 0.5])


def test_filtrar_durante_solo_devuelve_permitidas():
    idx, _ = indices.construir("exacta", V)
    pos, _ = indices.buscar(idx, np.array([[1.0, 0.0]]), 3, permitidas=np.array([2, 3]))
    assert pos.tolist() == [[3, 2, -1]]


def test_hnsw_filtrado_nunca_devuelve_una_prohibida():
    rng = np.random.default_rng(0)
    X = rng.normal(size=(200, 8))
    X /= np.linalg.norm(X, axis=1, keepdims=True)
    idx, _ = indices.construir("hnsw", X)
    permitidas = np.arange(0, 200, 10)
    pos, _ = indices.buscar(idx, X[:5], 10, permitidas)
    devueltas = set(pos[pos >= 0].tolist())
    assert devueltas and devueltas <= set(permitidas.tolist())


def test_recall_contra_exacta():
    assert indices.recall_contra_exacta(np.array([[1, 2, -1]]), np.array([[1, 2, 3]])) == pytest.approx(2 / 3)
    assert indices.recall_contra_exacta(np.array([[3, 2, 1]]), np.array([[1, 2, 3]])) == 1.0
