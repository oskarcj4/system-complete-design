"""Las consultas del ranker: quién pide, en qué instante t, y qué vio después de t."""
import pandas as pd

from reco import config


def _numerar(q: pd.DataFrame) -> pd.DataFrame:
    q = q.sort_values("userId", ignore_index=True)
    q.insert(0, "qid", range(len(q)))
    return q


def _etiquetas(q: pd.DataFrame, eventos: pd.DataFrame, umbral: float) -> pd.DataFrame:
    pos = eventos[eventos["rating"] >= umbral].merge(q, on="userId")
    pos = pos[pos["ts"] >= pos["t"]]
    return pos[["qid", "movieId"]].drop_duplicates().reset_index(drop=True)


def de_entrenamiento(train: pd.DataFrame, fraccion: float = config.FRACCION_PRUEBA,
                     minimo: int = config.MIN_HISTORIA,
                     umbral: float = config.UMBRAL_POSITIVO) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Por persona, el último tramo de su entrenamiento hace de futuro: t es el primer evento de ese tramo."""
    df = train.sort_values(["userId", "ts", "movieId"])
    g = df.groupby("userId")
    n = g["ts"].transform("size")
    cuantos = (n * fraccion).astype(int).clip(lower=1)
    ventana = df[(g.cumcount(ascending=False) < cuantos) & (n >= minimo)]
    q = ventana.groupby("userId", as_index=False)["ts"].min().rename(columns={"ts": "t"})
    q = _numerar(q)
    return q, _etiquetas(q, ventana, umbral)


def de_prueba(test: pd.DataFrame,
              umbral: float = config.UMBRAL_POSITIVO) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Una consulta por persona con algún positivo de prueba; t es su primer evento de prueba."""
    con_positivos = test.loc[test["rating"] >= umbral, "userId"].unique()
    q = test[test["userId"].isin(con_positivos)]
    q = q.groupby("userId", as_index=False)["ts"].min().rename(columns={"ts": "t"})
    q = _numerar(q)
    return q, _etiquetas(q, test, umbral)
