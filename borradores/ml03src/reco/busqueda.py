"""Elegir factores, regularización y alpha con una validación sacada del entrenamiento, nunca con la prueba."""
import itertools
import json

import pandas as pd

from reco import config, evaluar, factores, matriz, partir, popular


def validacion(train: pd.DataFrame, fraccion: float = config.FRACCION_VALIDACION):
    """Lo último de cada usuario en el entrenamiento hace de prueba. La prueba de verdad no se toca."""
    interno, val, _ = partir.por_usuario(train, fraccion)
    return interno, val


def combinaciones(nombre: str):
    rejilla = config.REJILLA[nombre]
    base = config.ALS if nombre == "als" else config.BPR
    for valores in itertools.product(*rejilla.values()):
        yield base | dict(zip(rejilla, valores))


def medir(nombre: str, params: dict, train: pd.DataFrame, test: pd.DataFrame, k: int = config.K) -> dict:
    m, usuarios, items = matriz.construir(train)
    U, V, segundos = factores.entrenar(nombre, m, params)
    f = factores.Factores(U, V, usuarios, items, params, nombre)
    relleno = popular.recomendador(popular.conteo(train))
    t = evaluar.por_usuario(factores.recomendador(f, relleno), train, test, k)
    return params | {"ndcg": round(t["ndcg"].mean(), 4), "recall": round(t["recall"].mean(), 4),
                     "segundos": round(segundos, 1)}


def buscar(modo: str = "por-usuario", nombre: str = "als", sobre_prueba: bool = False,
           guardar: bool = True) -> pd.DataFrame:
    train, test = partir.cargar(modo)
    a, b = (train, test) if sobre_prueba else validacion(train)
    tabla = pd.DataFrame([medir(nombre, p, a, b) for p in combinaciones(nombre)])
    tabla = tabla.sort_values("ndcg", ascending=False, ignore_index=True)
    donde = "la PRUEBA" if sobre_prueba else "validación"
    print(f"\n== {nombre}, modo {modo}: NDCG@{config.K} en {donde}, {len(tabla)} combinaciones")
    print(tabla.head(10).to_string(index=False))
    if guardar:
        config.INFORME.mkdir(parents=True, exist_ok=True)
        tabla.to_csv(config.INFORME / f"busqueda-{nombre}-{modo}.csv", index=False)
        archivo = config.MODELOS / f"elegidos-{modo}.json"
        archivo.parent.mkdir(parents=True, exist_ok=True)
        todos = json.loads(archivo.read_text(encoding="utf-8")) if archivo.exists() else {}
        todos[nombre] = {c: tabla.loc[0, c].item() for c in config.REJILLA[nombre]}
        archivo.write_text(json.dumps(todos, indent=2), encoding="utf-8")
        print(f"elegidos para {nombre}: {todos[nombre]} (en {archivo})")
    return tabla
