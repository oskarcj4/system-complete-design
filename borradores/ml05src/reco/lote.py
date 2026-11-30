"""El job en lote: arma las filas de entrenamiento y de prueba con sus features y sus etiquetas, y las guarda."""
import json
import time

import pandas as pd

from reco import config, consultas, features, partir


def ruta(modo: str, conjunto: str, fuga: bool = False, zona: str = config.ZONA_LOTE):
    sufijo = ("-fuga" if fuga else "") + ("" if zona == config.ZONA_LOTE else "-" + zona.replace("/", "_"))
    return config.FEATURES / modo / f"{conjunto}{sufijo}.parquet"


def armar_conjunto(modo: str, conjunto: str, fuga: bool = False,
                   zona: str = config.ZONA_LOTE) -> tuple[pd.DataFrame, dict]:
    train, test = partir.cargar(modo)
    peliculas = pd.read_parquet(config.PARQUET / "peliculas.parquet")
    if conjunto == "entrenar":
        q, etiquetas = consultas.de_entrenamiento(train)
    else:
        q, etiquetas = consultas.de_prueba(test)
    todo = pd.concat([train, test], ignore_index=True) if fuga else None
    t0 = time.perf_counter()
    filas = features.etiquetar(features.armar(train, peliculas, q, zona=zona, fuga=fuga, todo=todo), etiquetas)
    por_consulta = etiquetas.groupby("qid").size()
    encontrados = filas.groupby("qid")["y"].sum().reindex(por_consulta.index, fill_value=0)
    techo = encontrados / por_consulta
    meta = {"modo": modo, "conjunto": conjunto, "fuga": fuga, "zona": zona, "consultas": len(q),
            "filas": len(filas), "positivos": int(filas["y"].sum()), "etiquetas": len(etiquetas),
            "recall_de_candidatos": round(float(techo.mean()), 4),
            "segundos": round(time.perf_counter() - t0, 1)}
    return filas, meta


def guardar(modo: str, fuga: bool = False, zona: str = config.ZONA_LOTE) -> None:
    for conjunto in ("entrenar", "prueba"):
        filas, meta = armar_conjunto(modo, conjunto, fuga, zona)
        destino = ruta(modo, conjunto, fuga, zona)
        destino.parent.mkdir(parents=True, exist_ok=True)
        filas.to_parquet(destino, index=False)
        print(json.dumps(meta, ensure_ascii=False))


def cargar(modo: str, conjunto: str, fuga: bool = False, zona: str = config.ZONA_LOTE) -> pd.DataFrame:
    destino = ruta(modo, conjunto, fuga, zona)
    if not destino.exists():
        raise FileNotFoundError(f"falta {destino}: corre uv run reco features")
    return pd.read_parquet(destino)
