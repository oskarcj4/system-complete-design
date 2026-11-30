"""El informe: NDCG@10 contra el conteo de ML01, con intervalos pareados, y la calibración del binario."""
import numpy as np
import pandas as pd

from reco import bootstrap, calibrar, config, consultas, evaluar, lote, metricas, partir, popular, ranker


def listas(filas: pd.DataFrame, puntaje, k: int = config.K_RANKING) -> dict:
    """Los k mejores de cada consulta. A igual puntaje, gana el que el generador puso más arriba."""
    df = filas[["qid", "movieId", "pos_cand"]].assign(puntaje=np.asarray(puntaje))
    df = df.sort_values(["qid", "puntaje", "pos_cand"], ascending=[True, False, True])
    return {int(q): g["movieId"].head(k).tolist() for q, g in df.groupby("qid", sort=False)}


def por_consulta(filas: pd.DataFrame, puntaje, q: pd.DataFrame, etiquetas: pd.DataFrame,
                 k: int = config.K_RANKING) -> pd.DataFrame:
    rel = {int(qid): set(g.tolist()) for qid, g in etiquetas.groupby("qid")["movieId"]}
    ls = listas(filas, puntaje, k)
    out = []
    for qid, u in zip(q["qid"], q["userId"]):
        lista = ls.get(int(qid), [])
        out.append({"userId": int(u), "ndcg": metricas.ndcg_at_k(lista, dict.fromkeys(rel[qid], 1.0), k),
                    "recall": metricas.recall_at_k(lista, rel[qid], k)})
    return pd.DataFrame(out)


def fila(nombre: str, t: pd.DataFrame, base: pd.DataFrame) -> dict:
    lo, hi = bootstrap.intervalo(t["ndcg"])
    m = t.merge(base, on="userId", suffixes=("", "_base"))
    d, dlo, dhi = bootstrap.diferencia(m["ndcg"], m["ndcg_base"])
    return {"modelo": nombre, "usuarios": len(t), "ndcg@10": t["ndcg"].mean(), "desde": lo, "hasta": hi,
            "recall@10": t["recall"].mean(), "vs_conteo": d, "vs_desde": dlo, "vs_hasta": dhi}


def medir_modelos(modo: str, filas: pd.DataFrame, fuga: bool = False) -> dict:
    """NDCG por usuario de cada forma de ordenar los mismos candidatos."""
    _, test = partir.cargar(modo)
    q, etiquetas = consultas.de_prueba(test)
    out = {"candidatos en su orden": por_consulta(filas, -filas["pos_cand"].to_numpy(), q, etiquetas)}
    for tipo in ranker.TIPOS:
        out[tipo] = por_consulta(filas, ranker.puntuar(ranker.cargar(modo, tipo, fuga), filas), q, etiquetas)
    return out


def base_conteo(modo: str) -> pd.DataFrame:
    train, test = partir.cargar(modo)
    t = evaluar.por_usuario(popular.recomendador(popular.conteo(train)), train, test, config.K_RANKING)
    return t[["userId", "ndcg", "recall"]]


def calibracion(modo: str, filas: pd.DataFrame) -> pd.DataFrame:
    p = ranker.puntuar(ranker.cargar(modo, "binario"), filas)
    pc, y = calibrar.aplicar(calibrar.cargar(modo), p), filas["y"].to_numpy()
    print(f"\ntasa de positivos en prueba: {y.mean():.4f}")
    print("\nantes de calibrar:\n" + calibrar.fiabilidad(p, y).round(4).to_string())
    print("\ndespués de calibrar:\n" + calibrar.fiabilidad(pc, y).round(4).to_string())
    return pd.DataFrame([{"probabilidad": n, "log_loss": calibrar.log_loss(x, y), "ece": calibrar.ece(x, y),
                          "media": float(np.mean(x))} for n, x in [("sin calibrar", p), ("isotónica", pc)]])


def informe(modo: str) -> pd.DataFrame:
    filas = lote.cargar(modo, "prueba")
    base = base_conteo(modo)
    r = pd.DataFrame([fila("conteo (ML01)", base, base)]
                     + [fila(n, t, base) for n, t in medir_modelos(modo, filas).items()])
    pd.set_option("display.width", 160)
    print(f"== {modo}, {len(base)} usuarios de prueba, {config.CANDIDATOS} candidatos, k = {config.K_RANKING}")
    print(r.round(4).to_string(index=False))
    cal = calibracion(modo, filas)
    print("\n" + cal.round(4).to_string(index=False))
    destino = config.INFORME / modo
    destino.mkdir(parents=True, exist_ok=True)
    r.to_csv(destino / "ranking.csv", index=False)
    cal.to_csv(destino / "calibracion.csv", index=False)
    return r
