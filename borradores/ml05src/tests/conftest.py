"""Un catálogo de cuatro películas y seis eventos, con las cuentas hechas a mano en los comentarios."""
import pandas as pd
import pytest

EVENTOS = [  # usuario, película, nota, instante en UTC
    (1, 1, 5.0, "2018-01-01 10:00"), (1, 2, 3.0, "2018-01-02 10:00"),
    (2, 1, 4.0, "2018-01-01 12:00"), (2, 3, 4.5, "2018-01-03 12:00"), (2, 4, 4.0, "2018-01-20 12:00"),
    (3, 3, 4.0, "2018-01-02 03:00"),
]
FUTURO = [(1, 3, 4.0, "2018-01-15 00:00")]  # lo que la persona 1 hizo después de su consulta
CONSULTAS = [(0, 1, "2018-01-10 00:00"), (1, 3, "2018-01-02 08:00"), (2, 4, "2018-01-10 00:00")]


def _tabla(filas) -> pd.DataFrame:
    df = pd.DataFrame(filas, columns=["userId", "movieId", "rating", "ts"])
    df["ts"] = pd.to_datetime(df["ts"])
    return df


@pytest.fixture
def peliculas() -> pd.DataFrame:
    return pd.DataFrame({"movieId": [1, 2, 3, 4], "titulo": ["A", "B", "C", "D"],
                         "generos": [["Drama"], ["Comedy"], ["Drama", "Comedy"], ["Horror"]]})


@pytest.fixture
def eventos() -> pd.DataFrame:
    return _tabla(EVENTOS)


@pytest.fixture
def todo() -> pd.DataFrame:
    return _tabla(EVENTOS + FUTURO)


@pytest.fixture
def consultas() -> pd.DataFrame:
    q = pd.DataFrame(CONSULTAS, columns=["qid", "userId", "t"])
    q["t"] = pd.to_datetime(q["t"])
    return q
