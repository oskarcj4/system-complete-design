import numpy as np
import pytest
from implicit.cpu.als import AlternatingLeastSquares
from scipy import sparse
from threadpoolctl import threadpool_limits

from reco import explicar, factores

V = np.array([[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]])


def test_el_factor_del_ejemplo_resuelto_a_mano():
    A, b = explicar.ecuacion(V, explicar.gram(V), [0, 1], [2.0, 2.0], 1.0)
    assert A.tolist() == [[4.0, 1.0], [1.0, 4.0]]
    assert b.tolist() == [2.0, 2.0]
    assert explicar.factor_de(V, [0, 1], [2.0, 2.0], 1.0) == pytest.approx([0.4, 0.4])


def test_los_aportes_suman_el_puntaje_recalculado():
    total, aportes = explicar.explicar(V, np.array([0, 1]), [2.0, 2.0], 1.0, item=2)
    x = explicar.factor_de(V, [0, 1], [2.0, 2.0], 1.0)
    assert total == pytest.approx(V[2] @ x)
    assert total == pytest.approx(0.8)
    assert dict(aportes) == pytest.approx({0: 0.4, 1: 0.4})


def test_coincide_con_explain_de_implicit():
    rng = np.random.default_rng(0)
    m = sparse.csr_array((rng.random((20, 15)) < 0.3).astype(np.float32))
    c = factores.confianza(m, 5.0)
    with threadpool_limits(1, "blas"):
        modelo = AlternatingLeastSquares(factors=4, regularization=0.1, iterations=5, random_state=0)
        modelo.fit(c, show_progress=False)
    u = int(np.argmax(np.diff(c.indptr)))
    total, top, _ = modelo.explain(u, c, itemid=2, N=15)
    idx, conf = c.indices[c.indptr[u]:c.indptr[u + 1]], c.data[c.indptr[u]:c.indptr[u + 1]]
    nuestro_total, nuestro = explicar.explicar(modelo.item_factors, idx, conf, 0.1, 2, n=15)
    assert nuestro_total == pytest.approx(total, rel=1e-3)
    assert dict(nuestro) == pytest.approx(dict(top), rel=1e-3, abs=1e-5)
