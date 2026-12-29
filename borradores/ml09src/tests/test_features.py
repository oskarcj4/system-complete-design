from feed import features


def test_un_positivo_cambia_recientes_y_generos():
    u, i = features.Usuario(), features.Item()
    features.aplicar(u, i, 10, 5.0, ["Drama"])
    features.aplicar(u, i, 20, 2.0, ["Comedy"])
    assert u.recientes == [10] and u.vistos == {10, 20} and u.generos == {"Drama": 1}
    assert (i.n, i.suma, i.positivos) == (2, 7.0, 1)


def test_recientes_no_repite_y_se_recorta():
    u, i = features.Usuario(), features.Item()
    for m in list(range(25)) + [3]:
        features.aplicar(u, i, m, 5.0, [])
    assert u.recientes[:2] == [3, 24] and len(u.recientes) == 20 and len(set(u.recientes)) == 20


def test_fila_a_mano():
    u = features.Usuario(n=4, suma=14.0, generos={"Drama": 3, "Comedy": 1})
    i = features.Item(n=2, suma=9.0, positivos=2)
    f = features.fila(u, i, ["Drama"], {"item_item": 0.8, "popular": 2.0})
    assert f == [2.0, 4.5, 4.0, 3.5, 0.75, 0.8, 0.0, 1.0]
    assert len(f) == len(features.NOMBRES)
