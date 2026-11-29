"""El informe de «para ti»: el azar, el conteo de ML01, ALS, BPR y ALS con diversidad, con las mismas métricas."""
import numpy as np
import pandas as pd

from reco import azar, bootstrap, config, diversidad, evaluar, factores, matriz, partir, popular


def variantes(train: pd.DataFrame, modo: str, peso: float) -> dict:
    catalogo = np.sort(train["movieId"].unique())
    relleno = popular.recomendador(popular.conteo(train))
    out = {"azar": azar.recomendador(catalogo, semilla=1), "conteo": relleno}
    m, usuarios, items = matriz.construir(train)
    hechos = {}
    for nombre in factores.MODELOS:
        params = factores.elegidos(nombre, modo)
        U, V, segundos = factores.entrenar(nombre, m, params)
        print(f"{nombre}: {segundos:.1f} s de entrenamiento, {(U.nbytes + V.nbytes) / 1e6:.2f} MB de factores")
        hechos[nombre] = factores.Factores(U, V, usuarios, items, params, nombre)
        out[nombre] = factores.recomendador(hechos[nombre], relleno)
    out["als-diverso"] = factores.recomendador(hechos["als"], relleno, peso)
    return out


def tablas(modo: str, k: int = config.K, peso: float = config.DIVERSIDAD) -> tuple[dict, int]:
    train, test = partir.cargar(modo)
    out = {nombre: evaluar.por_usuario(r, train, test, k)
           for nombre, r in variantes(train, modo, peso).items()}
    usuarios = out["conteo"]["userId"].to_numpy()
    for nombre, t in out.items():
        assert (t["userId"].to_numpy() == usuarios).all(), f"{nombre}: otros usuarios"
    return out, train["movieId"].nunique()


def resumir(out: dict, n_items: int, generos: dict, k: int = config.K) -> pd.DataFrame:
    ref = out["conteo"]
    filas = []
    for nombre, t in out.items():
        r = evaluar.resumen(t, n_items, k)
        nlo, nhi = bootstrap.intervalo(t["ndcg"])
        dif, dlo, dhi = bootstrap.diferencia(t["ndcg"], ref["ndcg"])
        div = np.mean([diversidad.de_generos(lista, generos) for lista in t["lista"]])
        filas.append({
            "variante": nombre, "usuarios": r["usuarios"], "recall": round(r["recall"], 4),
            "ndcg": f"{r['ndcg']:.4f} [{nlo:.4f}, {nhi:.4f}]",
            "ndcg_vs_conteo": f"{dif:+.4f} [{dlo:+.4f}, {dhi:+.4f}]",
            "cobertura": round(r["cobertura"], 4), "diversidad": round(float(div), 4),
        })
    return pd.DataFrame(filas)


def informe(modo: str = "por-usuario", k: int = config.K, peso: float = config.DIVERSIDAD,
            guardar: bool = True) -> pd.DataFrame:
    out, n_items = tablas(modo, k, peso)
    peliculas = pd.read_parquet(config.PARQUET / "peliculas.parquet")
    generos = {int(m): list(g) for m, g in zip(peliculas["movieId"], peliculas["generos"])}
    tabla = resumir(out, n_items, generos, k)
    print(f"\n== modo {modo}, k = {k}, diversidad {peso}: media [intervalo del 95 %], {config.BOOTSTRAP_N} remuestreos")
    print(tabla.to_string(index=False))
    if guardar:
        config.INFORME.mkdir(parents=True, exist_ok=True)
        ruta = config.INFORME / f"{modo}-k{k}-d{peso}.csv"
        tabla.to_csv(ruta, index=False)
        print("guardado en", ruta)
    return tabla
