import numpy as np
import pandas as pd
import pytest

from reco import features, ranker


def sinteticas(consultas: int = 60, por_consulta: int = 10, semilla: int = 0) -> pd.DataFrame:
    """Dos positivos por consulta; solo la afinidad los delata, el resto de las features es ruido."""
    rng = np.random.default_rng(semilla)
    n = consultas * por_consulta
    df = pd.DataFrame(rng.random((n, len(features.FEATURES))), columns=features.FEATURES)
    df.insert(0, "qid", np.repeat(np.arange(consultas), por_consulta))
    df["y"] = np.tile([1, 1] + [0] * (por_consulta - 2), consultas).astype("int8")
    df["afinidad"] = 0.8 * df["y"] + 0.2 * rng.random(n)
    return df


def test_grupos_cuenta_tramos_contiguos():
    assert ranker.grupos([5, 5, 7, 7, 7, 9]).tolist() == [2, 3, 1]
    with pytest.raises(ValueError, match="dos tramos"):
        ranker.grupos([1, 2, 1])


def test_separar_aparta_consultas_enteras():
    df = sinteticas()
    ajuste, aparte = ranker.separar(df, fraccion=0.25)
    assert set(ajuste["qid"]).isdisjoint(set(aparte["qid"]))
    assert aparte["qid"].nunique() == 15 and len(ajuste) + len(aparte) == len(df)


def test_lambdamart_descarta_listas_sin_positivos():
    df = sinteticas(consultas=3)
    df.loc[df["qid"] == 1, "y"] = 0
    assert sorted(ranker.con_positivos(df)["qid"].unique()) == [0, 2]


@pytest.mark.parametrize("tipo", ranker.TIPOS)
def test_aprende_lo_que_delata_la_afinidad(tipo):
    df = sinteticas()
    b = ranker.entrenar(df, tipo)
    p = ranker.puntuar(b, df)
    assert p[df["y"] == 1].mean() > p[df["y"] == 0].mean()
    assert ranker.importancia(b).index[0] == "afinidad"
