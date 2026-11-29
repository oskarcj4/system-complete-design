import math

import numpy as np
import pytest
import torch

from reco import torres

I2 = torch.eye(2)


def test_perdida_sin_correccion_a_mano():
    # logits [[1, 0], [0, 1]]: cada fila pierde ln(1 + e^-1) = 0.3133
    loss = torres.perdida(I2, I2, torch.tensor([0, 1]), None, 1.0)
    assert loss.item() == pytest.approx(math.log(1 + math.exp(-1)), abs=1e-5)


def test_perdida_con_log_q_a_mano():
    # q = [0.5, 0.25]: la columna 0 sube ln 2 = 0.693 y la 1 sube ln 4 = 1.386
    log_q = torch.log(torch.tensor([0.5, 0.25]))
    loss = torres.perdida(I2, I2, torch.tensor([0, 1]), log_q, 1.0)
    assert loss.item() == pytest.approx((0.55144 + 0.16885) / 2, abs=1e-4)


def test_la_misma_pelicula_dos_veces_no_es_negativa_de_si_misma():
    u = torch.tensor([[1.0, 0.0], [0.0, 1.0]])
    v = torch.tensor([[0.0, 1.0], [1.0, 0.0]])
    loss = torres.perdida(u, v, torch.tensor([7, 7]), None, 1.0)
    assert loss.item() == pytest.approx(0.0, abs=1e-6)


def test_log_frecuencia():
    lq = torres.log_frecuencia(np.array([1, 1, 2]), 2)
    assert lq[1].item() == pytest.approx(math.log(2 / 3), abs=1e-6)
    assert lq[2].item() == pytest.approx(math.log(1 / 3), abs=1e-6)


def test_las_torres_devuelven_vectores_de_largo_uno():
    torch.manual_seed(0)
    m = torres.Torres(n_items=5, n_generos=3, dim=4)
    u = m.torre_usuario(torch.tensor([[0, 0, 0], [0, 2, 3]]))
    v = m.torre_item(torch.tensor([0, 4]), torch.tensor([[1.0, 0, 0], [0, 0.5, 0.5]]))
    assert u.shape == (2, 4) and v.shape == (2, 4)
    assert torch.allclose(u.norm(dim=1), torch.ones(2), atol=1e-5)
    assert torch.allclose(v.norm(dim=1), torch.ones(2), atol=1e-5)
