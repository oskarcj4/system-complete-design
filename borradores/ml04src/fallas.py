"""Provoca las fallas de la recuperación: uv run python fallas.py viejo | filtro | logq"""
import sys

import numpy as np

from reco import config, evaluar, indices, partir, popular, recuperar, torres


def viejo():
    """Un índice que no se rehízo: las películas que llegaron después no pueden salir nunca."""
    train, test = partir.cargar("global")
    vec = torres.cargar_vectores("global", "torres")
    conocidas, rel, vistos = set(train["movieId"]), evaluar.relevantes_de(test), evaluar.vistos_de(train)
    relleno = popular.recomendador(popular.conteo(train))
    for etiqueta, solo in (("viejo, solo lo del entrenamiento", True), ("rehecho, todo el catálogo", False)):
        esp = recuperar.Espacio(vec, solo_conocidas=solo)
        r = recuperar.recomendador(esp, indices.construir("hnsw", esp.V)[0], relleno)
        nuevas = aciertos = 0
        recalls = []
        for u, positivos in rel.items():
            lista = set(r(u, vistos.get(u, set()), config.K))
            nuevas += len(positivos - conocidas)
            aciertos += len(lista & (positivos - conocidas))
            recalls.append(len(lista & positivos) / len(positivos))
        print(f"{etiqueta}: {len(esp.movies)} vectores; recall@{config.K} {np.mean(recalls):.4f}; "
              f"positivos de películas nuevas encontrados: {aciertos} de {nuevas}")


def _relleno(filas: list, k: int) -> np.ndarray:
    out = np.full((len(filas), k), -1)
    for i, f in enumerate(filas):
        out[i, :len(f)] = f[:k]
    return out


def filtro(fraccion: float = 0.02):
    """Un filtro que deja pasar muy poco: filtrar después devuelve listas cortas."""
    esp = recuperar.Espacio(torres.cargar_vectores("por-usuario", "torres"))
    permitidas, Q, k = esp.permitidas(fraccion), esp.U, config.K
    conjunto = set(permitidas.tolist())
    print(f"pasan el filtro {len(permitidas)} de {len(esp.movies)} películas ({100 * fraccion:.0f} % con stock)")
    exacta, _ = indices.buscar(indices.construir("exacta", esp.V)[0], Q, k, permitidas)
    hnsw = indices.cargar("por-usuario", "torres", "hnsw")
    sin, _ = indices.buscar(hnsw, Q, k)
    despues = _relleno([[p for p in fila if p in conjunto] for fila in sin], k)
    durante, _ = indices.buscar(hnsw, Q, k, permitidas)
    for etiqueta, pos in (("HNSW y filtrar después", despues), ("HNSW filtrando durante", durante)):
        print(f"{etiqueta}: devuelve {(pos >= 0).sum(1).mean():.1f} de {k}; "
              f"recall contra la exacta filtrada {indices.recall_contra_exacta(pos, exacta):.4f}")
    try:
        from reco import catalogo, pg
        conn = pg.conectar()
    except SystemExit as e:
        print(f"pgvector: se salta ({e})")
        return
    pg.cargar(conn, esp.movies, esp.V, catalogo.en_stock(esp.movies, fraccion))
    for iterativo in (False, True):
        pg.ajustar(conn, iterativo=iterativo)
        n = [len(pg.buscar(conn, q, k, solo_stock=True)) for q in Q[:100]]
        print(f"pgvector, iterative_scan {'relaxed_order' if iterativo else 'off'}: devuelve {np.mean(n):.1f} de {k}")
    pg.cargar(conn, esp.movies, esp.V, catalogo.en_stock(esp.movies))
    print("pgvector: la tabla vuelve al stock normal")


def logq():
    """Sin la corrección por frecuencia: cuánto de cada lista sale de las 100 películas más populares."""
    train, _ = partir.cargar("por-usuario")
    top = set(int(m) for m in popular.conteo(train).index[:config.K])
    for nom in ("torres", "torres-sin-logq"):
        esp = recuperar.Espacio(torres.cargar_vectores("por-usuario", nom))
        pos, _ = indices.buscar(indices.construir("exacta", esp.V)[0], esp.U, config.K)
        parte = np.mean([len({int(esp.movies[p]) for p in fila} & top) / config.K for fila in pos])
        distintas = len({int(esp.movies[p]) for fila in pos for p in fila})
        print(f"{nom}: {100 * parte:.1f} % de cada lista sale de las {config.K} más populares; "
              f"{distintas} películas distintas en todas las listas")


ESCENARIOS = {"viejo": viejo, "filtro": filtro, "logq": logq}

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ESCENARIOS:
        sys.exit(f"uso: uv run python fallas.py {' | '.join(ESCENARIOS)}")
    ESCENARIOS[sys.argv[1]]()
