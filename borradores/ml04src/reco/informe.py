"""El informe de la recuperación: qué tanto de lo que le gustó a cada persona entra en sus 100 candidatos."""
import numpy as np
import pandas as pd

from reco import azar, bootstrap, catalogo, config, evaluar, indices, partir, popular, recuperar, torres


def indexar(modo: str, nom: str) -> pd.DataFrame:
    """Construye y guarda los tres índices, y los mide contra la búsqueda exacta con las consultas reales."""
    esp = recuperar.Espacio(torres.cargar_vectores(modo, nom))
    Q, filas, exacta = esp.U, [], None
    for tipo in indices.TIPOS:
        idx, seg = indices.construir(tipo, esp.V)
        indices.guardar(idx, modo, nom, tipo)
        pos, _ = indices.buscar(idx, Q, config.K)
        exacta = pos if tipo == "exacta" else exacta
        filas.append({"indice": tipo, "vectores": idx.ntotal, "construccion_s": round(seg, 3),
                      "MB": round(indices.tamano(idx) / 1e6, 2),
                      "recall_vs_exacta": round(indices.recall_contra_exacta(pos, exacta), 4),
                      **indices.latencias(idx, Q, config.K)})
    tabla = pd.DataFrame(filas)
    print(f"\n== {nom}, {len(Q)} consultas, k = {config.K}")
    print(tabla.to_string(index=False))
    return tabla


def medir_pg(modo: str, nom: str, consultas: int = 200) -> pd.DataFrame:
    """Carga los vectores en pgvector y lo mide como a FAISS: recall contra la exacta y latencia por consulta."""
    from reco import pg
    esp = recuperar.Espacio(torres.cargar_vectores(modo, nom))
    Q = esp.U[:consultas]
    exacta, _ = indices.buscar(indices.construir("exacta", esp.V)[0], Q, config.K)
    conn = pg.conectar()
    seg = pg.cargar(conn, esp.movies, esp.V, catalogo.en_stock(esp.movies))
    posicion = {int(m): i for i, m in enumerate(esp.movies)}
    filas = []
    for ef in (40, config.PG_EF, 400):
        pg.ajustar(conn, ef=ef)
        pos = np.full((len(Q), config.K), -1)
        for i, q in enumerate(Q):
            ids = [posicion[m] for m in pg.buscar(conn, q, config.K)]
            pos[i, :len(ids)] = ids
        filas.append({"ef_search": ef, "devueltos": round(float((pos >= 0).sum(1).mean()), 1),
                      "recall_vs_exacta": round(indices.recall_contra_exacta(pos, exacta), 4),
                      **pg.latencias(conn, Q, config.K)})
    tabla = pd.DataFrame(filas)
    print(f"\n== pgvector: {len(esp.movies)} filas e índice en {seg:.1f} s, {len(Q)} consultas, k = {config.K}")
    print(tabla.to_string(index=False))
    print("\n" + pg.plan(conn, Q[0], config.K))
    return tabla


def variantes(modo: str, train: pd.DataFrame, nom: str) -> dict:
    todas = np.sort(train["movieId"].unique())
    relleno = popular.recomendador(popular.conteo(train))
    out = {"azar": azar.recomendador(todas, semilla=1), "conteo": relleno}
    for otro in (torres.nombre(logq, txt) for txt in (False, True) for logq in (True, False)):
        if torres.ruta(modo, otro, "npz").exists():
            esp = recuperar.Espacio(torres.cargar_vectores(modo, otro))
            out[f"{otro} exacta"] = recuperar.recomendador(esp, indices.construir("exacta", esp.V)[0], relleno)
    esp = recuperar.Espacio(torres.cargar_vectores(modo, nom))
    for tipo in ("hnsw", "ivfpq"):
        out[f"{nom} {tipo}"] = recuperar.recomendador(esp, indices.cargar(modo, nom, tipo), relleno)
    return out


def resumir(out: dict, n_items: int, k: int = config.K) -> pd.DataFrame:
    ref, filas = out["conteo"], []
    for nombre, t in out.items():
        r = evaluar.resumen(t, n_items, k)
        lo, hi = bootstrap.intervalo(t["recall"])
        dif, dlo, dhi = bootstrap.diferencia(t["recall"], ref["recall"])
        filas.append({"variante": nombre, "usuarios": r["usuarios"],
                      f"recall@{k}": f"{r['recall']:.4f} [{lo:.4f}, {hi:.4f}]",
                      "vs_conteo": f"{dif:+.4f} [{dlo:+.4f}, {dhi:+.4f}]",
                      "cobertura": round(r["cobertura"], 4)})
    return pd.DataFrame(filas)


def informe(modo: str, nom: str, k: int = config.K, guardar: bool = True) -> pd.DataFrame:
    train, test = partir.cargar(modo)
    out = {n: evaluar.por_usuario(r, train, test, k) for n, r in variantes(modo, train, nom).items()}
    tabla = resumir(out, train["movieId"].nunique(), k)
    print(f"\n== modo {modo}, k = {k}: media [intervalo del 95 %], {config.BOOTSTRAP_N} remuestreos")
    print(tabla.to_string(index=False))
    if guardar:
        config.INFORME.mkdir(parents=True, exist_ok=True)
        ruta = config.INFORME / f"{modo}-{nom}-k{k}.csv"
        tabla.to_csv(ruta, index=False)
        print("guardado en", ruta)
    return tabla
