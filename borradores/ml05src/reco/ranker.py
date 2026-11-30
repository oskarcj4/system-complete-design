"""Los dos rankers con LightGBM: uno binario, que predice probabilidades, y LambdaMART, que solo ordena."""
import lightgbm as lgb
import numpy as np
import pandas as pd

from reco import calibrar, config, features, lote

TIPOS = ("binario", "lambdamart")


def grupos(qid) -> np.ndarray:
    """Cuántas filas tiene cada consulta, en el orden en que aparecen. Exige que cada consulta esté junta."""
    q = np.asarray(qid)
    if len(q) == 0:
        return np.array([], dtype=int)
    inicios = np.r_[0, np.flatnonzero(q[1:] != q[:-1]) + 1]
    if len(np.unique(q[inicios])) != len(inicios):
        raise ValueError("una consulta aparece en dos tramos: ordena las filas por qid antes de entrenar")
    return np.diff(np.r_[inicios, len(q)])


def separar(filas: pd.DataFrame, fraccion: float = config.FRACCION_CALIBRACION,
            semilla: int = config.SEMILLA) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Aparta consultas enteras, no filas: una persona no puede quedar en los dos lados."""
    qids = np.sort(filas["qid"].unique())
    rng = np.random.default_rng(semilla)
    aparte = rng.choice(qids, size=max(1, int(len(qids) * fraccion)), replace=False)
    m = filas["qid"].isin(aparte)
    return filas[~m], filas[m]


def con_positivos(filas: pd.DataFrame) -> pd.DataFrame:
    """LambdaMART aprende de pares (positivo, negativo): una lista sin positivos no le enseña nada."""
    return filas[filas.groupby("qid")["y"].transform("max") > 0]


def entrenar(filas: pd.DataFrame, tipo: str) -> lgb.Booster:
    if tipo == "binario":
        m = lgb.LGBMClassifier(objective="binary", **config.ARBOLES)
        m.fit(filas[features.FEATURES], filas["y"])
    elif tipo == "lambdamart":
        filas = con_positivos(filas)
        m = lgb.LGBMRanker(objective="lambdarank", **config.ARBOLES)
        m.fit(filas[features.FEATURES], filas["y"], group=grupos(filas["qid"]))
    else:
        raise ValueError(f"tipo desconocido: {tipo}")
    return m.booster_


def puntuar(booster: lgb.Booster, filas: pd.DataFrame) -> np.ndarray:
    return booster.predict(filas[features.FEATURES])


def importancia(booster: lgb.Booster) -> pd.Series:
    gan = booster.feature_importance(importance_type="gain")
    s = pd.Series(gan, index=booster.feature_name(), name="ganancia")
    return (s / s.sum()).sort_values(ascending=False)


def ruta(modo: str, tipo: str, fuga: bool = False):
    return config.MODELOS / modo / f"{tipo}{'-fuga' if fuga else ''}.txt"


def cargar(modo: str, tipo: str, fuga: bool = False) -> lgb.Booster:
    r = ruta(modo, tipo, fuga)
    if not r.exists():
        raise FileNotFoundError(f"falta {r}: corre uv run reco entrenar")
    return lgb.Booster(model_file=str(r))


def guardar(modo: str, fuga: bool = False) -> None:
    ajuste, aparte = separar(lote.cargar(modo, "entrenar", fuga))
    print(f"consultas: {ajuste['qid'].nunique()} para ajustar, {aparte['qid'].nunique()} para calibrar")
    for tipo in TIPOS:
        b = entrenar(ajuste, tipo)
        r = ruta(modo, tipo, fuga)
        r.parent.mkdir(parents=True, exist_ok=True)
        b.save_model(str(r))
        print(f"\n== {tipo}: {b.num_trees()} árboles en {r}")
        print(importancia(b).round(3).to_string())
        if tipo == "binario" and not fuga:
            calibrar.guardar(modo, calibrar.ajustar(puntuar(b, aparte), aparte["y"].to_numpy()))
