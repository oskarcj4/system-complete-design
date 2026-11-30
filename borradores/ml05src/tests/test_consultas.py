import pandas as pd

from reco import consultas


def tabla(filas) -> pd.DataFrame:
    df = pd.DataFrame(filas, columns=["userId", "movieId", "rating", "dia"])
    df["ts"] = pd.Timestamp("2018-01-01") + pd.to_timedelta(df["dia"], unit="D")
    return df.drop(columns="dia")


def test_entrenamiento_usa_el_ultimo_tramo_como_futuro():
    diez = [(1, d, 3.0, d) for d in range(1, 10)] + [(1, 10, 5.0, 10)]
    tres = [(2, 20 + d, 4.0, d) for d in range(1, 4)]  # menos de 5 eventos: no arma consulta
    q, etiquetas = consultas.de_entrenamiento(tabla(diez + tres))
    assert q["userId"].tolist() == [1]
    assert q["t"].tolist() == [pd.Timestamp("2018-01-11")]
    assert list(zip(etiquetas["qid"], etiquetas["movieId"])) == [(0, 10)]


def test_prueba_solo_con_positivos_y_t_en_el_primer_evento():
    test = tabla([(1, 20, 3.0, 12), (1, 21, 4.5, 13), (2, 22, 2.0, 12)])
    q, etiquetas = consultas.de_prueba(test)
    assert q["userId"].tolist() == [1]
    assert q["t"].tolist() == [pd.Timestamp("2018-01-13")]
    assert list(zip(etiquetas["qid"], etiquetas["movieId"])) == [(0, 21)]
