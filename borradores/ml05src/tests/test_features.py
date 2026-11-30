import pandas as pd
import pytest

from reco import features


def por_qid(df: pd.DataFrame, qid: int) -> pd.DataFrame:
    return df[df["qid"] == qid].set_index("movieId")


def test_solo_cuenta_lo_anterior_a_t(eventos, peliculas, consultas):
    f = features.armar(eventos, peliculas, consultas)
    q0 = por_qid(f, 0)
    # la 4 solo tiene un evento del 20 de enero: el 10 no existía; la 1 y la 2 ya las vio
    assert q0.index.tolist() == [3]
    r = q0.loc[3]
    assert (r.pop_total, r.pop_30d, r.edad_dias, r.n_usuario, r.vistas_dia) == (2, 2, 8, 2, 0)
    assert r.media_item == pytest.approx(4.25) and r.media_usuario == pytest.approx(4.0)
    assert r.dias_desde_ultima == pytest.approx(7 + 14 / 24)
    assert r.afinidad == pytest.approx(1.0)


def test_con_fuga_entra_el_futuro(eventos, todo, peliculas, consultas):
    r = por_qid(features.armar(eventos, peliculas, consultas, fuga=True, todo=todo), 0).loc[3]
    # el 4.0 del 15 de enero se cuela en la película y en la persona
    assert (r.pop_total, r.n_usuario) == (3, 3)
    assert r.dias_desde_ultima == pytest.approx(-5.0)
    with pytest.raises(ValueError, match="todo"):
        features.armar(eventos, peliculas, consultas, fuga=True)


def test_el_dia_depende_de_la_zona(eventos, peliculas, consultas):
    # el evento de las 03:00 UTC del 2 de enero es el 1 de enero a las 21:00 en Ciudad de México
    utc = por_qid(features.armar(eventos, peliculas, consultas), 1)
    mx = por_qid(features.armar(eventos, peliculas, consultas, zona="America/Mexico_City"), 1)
    assert utc.index.tolist() == mx.index.tolist() == [1]
    assert (utc.loc[1, "vistas_dia"], mx.loc[1, "vistas_dia"]) == (1, 0)


def test_sin_historia_recibe_lo_popular_y_el_tope(eventos, peliculas, consultas):
    q2 = por_qid(features.armar(eventos, peliculas, consultas), 2)
    assert q2.index.tolist() == [1, 3]  # empatan en 2 positivos: decide el movieId
    assert q2["pos_cand"].tolist() == [1, 2]
    assert q2["n_usuario"].tolist() == [0, 0] and q2["afinidad"].tolist() == [0.0, 0.0]
    assert por_qid(features.armar(eventos, peliculas, consultas, c=1), 2).index.tolist() == [1]


def test_etiquetar_y_orden(eventos, peliculas, consultas):
    f = features.armar(eventos, peliculas, consultas)
    assert f["qid"].is_monotonic_increasing
    e = features.etiquetar(f, pd.DataFrame({"qid": [0], "movieId": [3]}))
    assert e.set_index(["qid", "movieId"])["y"].to_dict() == {(0, 3): 1, (1, 1): 0, (2, 1): 0, (2, 3): 0}
