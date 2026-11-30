"""Provoca las fallas de la guía, de a una: uv run python fallas.py fuga | skew | grupos."""
import argparse

import lightgbm as lgb
import numpy as np
import pandas as pd

from reco import config, consultas, features, informe, lote, partir, ranker

MODO = "por-usuario"


def _ndcg(filas: pd.DataFrame, booster: lgb.Booster) -> float:
    _, test = partir.cargar(MODO)
    q, etiquetas = consultas.de_prueba(test)
    return float(informe.por_consulta(filas, ranker.puntuar(booster, filas), q, etiquetas)["ndcg"].mean())


def fuga() -> None:
    """Las features calculadas con todo, también lo que pasó después de t. El NDCG offline miente."""
    lote.guardar(MODO, fuga=True)
    ranker.guardar(MODO, fuga=True)
    honesto, tramposo = ranker.cargar(MODO, "lambdamart"), ranker.cargar(MODO, "lambdamart", fuga=True)
    prueba, prueba_fuga = lote.cargar(MODO, "prueba"), lote.cargar(MODO, "prueba", fuga=True)
    print("\nNDCG@10 en prueba:")
    print(f"  honesto, features honestas:        {_ndcg(prueba, honesto):.4f}")
    print(f"  con fuga, features con fuga:       {_ndcg(prueba_fuga, tramposo):.4f}   <- lo que ves offline")
    print(f"  con fuga, features honestas:       {_ndcg(prueba, tramposo):.4f}   <- lo que pasa al servir")
    print("\nimportancia del modelo con fuga:\n" + ranker.importancia(tramposo).head(4).round(3).to_string())


def skew(zona: str) -> None:
    """El lote cuenta los días en UTC y el servicio en la zona de la persona. Nadie da un error."""
    lote.guardar(MODO, zona=zona)
    utc, local = lote.cargar(MODO, "prueba"), lote.cargar(MODO, "prueba", zona=zona)
    m = utc.merge(local, on=["qid", "movieId"], suffixes=("_utc", "_local"))
    distintas = m["vistas_dia_utc"] != m["vistas_dia_local"]
    qd = m.loc[distintas, "qid"].nunique()
    print(f"\nfilas con vistas_dia distinta: {int(distintas.sum())} de {len(m)}, en {qd} consultas de {m['qid'].nunique()}")
    print("otras features distintas:", [f for f in features.FEATURES if f != "vistas_dia"
                                         and not np.allclose(m[f + "_utc"], m[f + "_local"], equal_nan=True)])
    b = ranker.cargar(MODO, "lambdamart")
    print(f"NDCG@10 con las features del lote ({config.ZONA_LOTE}): {_ndcg(utc, b):.4f}")
    print(f"NDCG@10 con las del servicio ({zona}):  {_ndcg(local, b):.4f}")


def grupos() -> None:
    """Las filas mezcladas y los tamaños de grupo contados igual: LightGBM entrena sin quejarse."""
    ajuste, _ = ranker.separar(lote.cargar(MODO, "entrenar"))
    ajuste = ranker.con_positivos(ajuste)
    mezcladas = ajuste.sample(frac=1.0, random_state=config.SEMILLA)
    tamanos = mezcladas["qid"].value_counts(sort=False).to_numpy()
    print(f"filas: {len(mezcladas)}, suma de los grupos: {tamanos.sum()}")
    try:
        ranker.grupos(mezcladas["qid"])
    except ValueError as e:
        print("ranker.grupos lo frena:", e)
    m = lgb.LGBMRanker(objective="lambdarank", **config.ARBOLES)
    m.fit(mezcladas[features.FEATURES], mezcladas["y"], group=tamanos)
    prueba = lote.cargar(MODO, "prueba")
    print(f"\nNDCG@10 con los grupos bien armados: {_ndcg(prueba, ranker.cargar(MODO, 'lambdamart')):.4f}")
    print(f"NDCG@10 con las filas mezcladas:     {_ndcg(prueba, m.booster_):.4f}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("falla", choices=["fuga", "skew", "grupos"])
    p.add_argument("--zona", default="America/Mexico_City")
    a = p.parse_args()
    if a.falla == "fuga":
        fuga()
    elif a.falla == "skew":
        skew(a.zona)
    else:
        grupos()
