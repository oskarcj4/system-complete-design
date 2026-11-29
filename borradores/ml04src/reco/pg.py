"""El mismo índice dentro de PostgreSQL con pgvector: la tabla, la carga y la búsqueda con y sin filtro."""
import time

import numpy as np
import psycopg
from pgvector.psycopg import register_vector

from reco import config


def conectar() -> psycopg.Connection:
    try:
        conn = psycopg.connect(config.PG_URL, autocommit=True)
    except psycopg.OperationalError as e:
        raise SystemExit(f"no hay PostgreSQL en {config.PG_URL}: corre docker compose up -d ({e})") from None
    register_vector(conn)
    return conn


def cargar(conn: psycopg.Connection, movies: np.ndarray, V: np.ndarray, stock: np.ndarray) -> float:
    """Rehace la tabla con estos vectores y construye el HNSW después de cargar. Devuelve los segundos."""
    t0, d = time.perf_counter(), V.shape[1]
    with conn.transaction():
        conn.execute("DROP TABLE IF EXISTS vectores")
        conn.execute(f"CREATE TABLE vectores (movie_id integer PRIMARY KEY, "
                     f"en_stock boolean NOT NULL, v vector({int(d)}) NOT NULL)")
        with conn.cursor() as cur:
            cur.executemany("INSERT INTO vectores (movie_id, en_stock, v) VALUES (%s, %s, %s)",
                            [(int(m), bool(s), v) for m, s, v in zip(movies, stock, V.astype(np.float32))])
        conn.execute(f"CREATE INDEX vectores_hnsw ON vectores USING hnsw (v vector_ip_ops) "
                     f"WITH (m = {config.HNSW['m']}, ef_construction = {config.HNSW['ef_construccion']})")
    conn.execute("ANALYZE vectores")
    return time.perf_counter() - t0


def ajustar(conn: psycopg.Connection, ef: int = config.PG_EF, iterativo: bool = False) -> None:
    """Los dos parámetros de la sesión que cambian lo que devuelve el HNSW de pgvector."""
    conn.execute(f"SET hnsw.ef_search = {int(ef)}")
    conn.execute(f"SET hnsw.iterative_scan = {'relaxed_order' if iterativo else 'off'}")


def buscar(conn: psycopg.Connection, q: np.ndarray, k: int, solo_stock: bool = False) -> list[int]:
    """Los k movie_id más cercanos. <#> es el producto interno con el signo cambiado: se ordena de menor a mayor."""
    filtro = "WHERE en_stock" if solo_stock else ""
    filas = conn.execute(f"SELECT movie_id FROM vectores {filtro} ORDER BY v <#> %s LIMIT %s",
                         (q.astype(np.float32), k)).fetchall()
    return [f[0] for f in filas]


def plan(conn: psycopg.Connection, q: np.ndarray, k: int, solo_stock: bool = False) -> str:
    filtro = "WHERE en_stock" if solo_stock else ""
    filas = conn.execute(f"EXPLAIN SELECT movie_id FROM vectores {filtro} ORDER BY v <#> %s LIMIT %s",
                         (q.astype(np.float32), k)).fetchall()
    return "\n".join(f[0] for f in filas)


def latencias(conn: psycopg.Connection, Q: np.ndarray, k: int, solo_stock: bool = False) -> dict:
    """Una consulta por vez, con la ida y vuelta a la base incluida."""
    ms = []
    for q in Q:
        t0 = time.perf_counter()
        buscar(conn, q, k, solo_stock)
        ms.append(1000 * (time.perf_counter() - t0))
    return {"p50_ms": round(float(np.percentile(ms, 50)), 3), "p99_ms": round(float(np.percentile(ms, 99)), 3)}
