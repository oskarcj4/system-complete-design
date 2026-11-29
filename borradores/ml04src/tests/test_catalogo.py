import numpy as np
import pandas as pd

from reco import catalogo, ejemplos

PELICULAS = pd.DataFrame({"movieId": [30, 10, 20, 40], "titulo": ["C", "A", "B", "D"],
                          "generos": [["Drama"], ["Comedy", "Drama"], [], ["Comedy"]]})
TRAIN = pd.DataFrame({"userId": [1, 1, 2], "movieId": [30, 10, 30], "rating": [5.0, 4.0, 3.0]})


def test_numeros_y_desconocidas():
    cat = catalogo.Catalogo(PELICULAS, TRAIN)
    assert cat.idx == {10: 1, 30: 2} and cat.n_items == 2
    assert cat.ids([30, 20, 10]).tolist() == [2, 0, 1]


def test_generos_divididos_por_cuantos_tiene():
    cat = catalogo.Catalogo(PELICULAS, TRAIN)
    assert cat.generos == ["Comedy", "Drama"]
    assert cat.multi_hot([10, 20, 40]).tolist() == [[0.5, 0.5], [0.0, 0.0], [1.0, 0.0]]
    assert cat.tabla_generos().tolist() == [[0.0, 0.0], [0.5, 0.5], [0.0, 1.0]]


def test_stock_estable_sin_importar_el_orden():
    a = catalogo.en_stock([1, 2, 3, 4, 5], 0.5)
    b = catalogo.en_stock([5, 4, 3, 2, 1], 0.5)
    assert a.tolist() == b[::-1].tolist()
    assert not catalogo.en_stock([1, 2], 0.0).any() and catalogo.en_stock([1, 2], 1.0).all()


def test_rellenar():
    assert ejemplos.rellenar([5, 6, 7], 2) == [6, 7]
    assert ejemplos.rellenar([5], 3) == [0, 0, 5]


def test_pares_en_orden_de_tiempo_y_sin_negativos():
    ts = pd.to_datetime([3, 1, 2, 4], unit="s")
    train = pd.DataFrame({"userId": [1, 1, 1, 1], "movieId": [30, 10, 20, 40],
                          "rating": [5.0, 4.0, 4.5, 2.0], "ts": ts})
    pos = ejemplos.positivos(train)
    hist, obj = ejemplos.pares(pos, {10: 1, 20: 2, 30: 3}, 2)
    assert hist.tolist() == [[0, 1], [1, 2]] and obj.tolist() == [2, 3]
    usuarios, actual = ejemplos.historias_actuales(pos, {10: 1, 20: 2, 30: 3}, 2)
    assert usuarios == [1] and actual.tolist() == [[2, 3]]
