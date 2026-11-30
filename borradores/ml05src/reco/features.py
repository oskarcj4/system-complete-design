"""Candidatos y features de cada consulta con lo que se sabía en su instante t. La misma definición sirve al lote y a la API."""
import duckdb
import pandas as pd

from reco import config

FEATURES = ["pos_cand", "pop_total", "pop_30d", "media_item", "edad_dias",
            "n_usuario", "media_usuario", "dias_desde_ultima", "vistas_dia", "afinidad"]

CANDIDATOS_SQL = """
WITH
por_instante AS (
    SELECT movieId, ts, count(*) FILTER (WHERE rating >= $umbral) AS pos,
           count(*) AS n, sum(rating) AS suma
    FROM eventos GROUP BY movieId, ts
),
acum AS (
    SELECT movieId, ts, sum(pos) OVER w AS pos_acum, sum(n) OVER w AS n_acum,
           sum(suma) OVER w AS suma_acum, min(ts) OVER (PARTITION BY movieId) AS primera
    FROM por_instante
    WINDOW w AS (PARTITION BY movieId ORDER BY ts)
),
grilla AS (
    SELECT q.qid, q.userId, q.t, q.t - to_days(CAST($ventana AS INTEGER)) AS t30, m.movieId
    FROM consultas q CROSS JOIN (SELECT DISTINCT movieId FROM eventos) m
),
pit AS (
    SELECT g.*, a.pos_acum, a.n_acum, a.suma_acum, a.primera
    FROM grilla g ASOF JOIN acum a ON g.movieId = a.movieId AND g.t > a.ts
),
vistos AS (
    SELECT DISTINCT q.qid, e.movieId
    FROM consultas q JOIN eventos e ON e.userId = q.userId AND e.ts < q.t
),
ordenados AS (
    SELECT p.*, row_number() OVER (PARTITION BY p.qid ORDER BY p.pos_acum DESC, p.movieId) AS pos_cand
    FROM pit p
    WHERE p.pos_acum > 0
      AND NOT EXISTS (SELECT 1 FROM vistos v WHERE v.qid = p.qid AND v.movieId = p.movieId)
),
elegidos AS (
    SELECT o.*, coalesce(h.pos_acum, 0) AS pos_antes
    FROM (SELECT * FROM ordenados WHERE pos_cand <= $c) o
    ASOF LEFT JOIN acum h ON o.movieId = h.movieId AND o.t30 > h.ts
),
"""

ITEM_PIT = """
item_f AS (
    SELECT qid, movieId, pos_acum AS pop_total, pos_acum - pos_antes AS pop_30d,
           suma_acum / n_acum AS media_item, date_diff('day', primera, t) AS edad_dias
    FROM elegidos
),
"""

ITEM_FUGA = """
totales AS (
    SELECT movieId, count(*) FILTER (WHERE rating >= $umbral) AS pos, count(*) AS n, sum(rating) AS suma
    FROM todo GROUP BY movieId
),
item_f AS (
    SELECT c.qid, c.movieId, f.pos AS pop_total, c.pos_acum - c.pos_antes AS pop_30d,
           f.suma / f.n AS media_item, date_diff('day', c.primera, c.t) AS edad_dias
    FROM elegidos c JOIN totales f ON f.movieId = c.movieId
),
"""

USUARIO_SQL = """
usuario_f AS (
    SELECT q.qid, count(e.movieId) AS n_usuario, avg(e.rating) AS media_usuario,
           date_diff('second', max(e.ts), q.t) / 86400.0 AS dias_desde_ultima,
           count(e.movieId) FILTER (WHERE e.dia = q.dia) AS vistas_dia
    FROM consultas q LEFT JOIN {perfil} e ON e.userId = q.userId {antes}
    GROUP BY q.qid, q.t, q.dia
),
generos_usuario AS (
    SELECT q.qid, g.genero, count(*) AS n
    FROM consultas q
    JOIN {perfil} e ON e.userId = q.userId {antes} AND e.rating >= $umbral
    JOIN generos g ON g.movieId = e.movieId
    GROUP BY q.qid, g.genero
),
positivos_usuario AS (
    SELECT q.qid, count(*) AS n
    FROM consultas q JOIN {perfil} e ON e.userId = q.userId {antes} AND e.rating >= $umbral
    GROUP BY q.qid
),
afinidad_f AS (
    SELECT c.qid, c.movieId, max(CAST(gu.n AS DOUBLE) / p.n) AS afinidad
    FROM elegidos c
    JOIN generos g ON g.movieId = c.movieId
    JOIN generos_usuario gu ON gu.qid = c.qid AND gu.genero = g.genero
    JOIN positivos_usuario p ON p.qid = c.qid
    GROUP BY c.qid, c.movieId
)
SELECT c.qid, c.userId, c.movieId, c.pos_cand, i.pop_total, i.pop_30d, i.media_item, i.edad_dias,
       u.n_usuario, u.media_usuario, u.dias_desde_ultima, u.vistas_dia,
       coalesce(a.afinidad, 0) AS afinidad
FROM elegidos c
JOIN item_f i ON i.qid = c.qid AND i.movieId = c.movieId
JOIN usuario_f u ON u.qid = c.qid
LEFT JOIN afinidad_f a ON a.qid = c.qid AND a.movieId = c.movieId
ORDER BY c.qid, c.pos_cand
"""


def sql(fuga: bool = False) -> str:
    if fuga:
        return CANDIDATOS_SQL + ITEM_FUGA + USUARIO_SQL.format(perfil="todo", antes="")
    return CANDIDATOS_SQL + ITEM_PIT + USUARIO_SQL.format(perfil="eventos", antes="AND e.ts < q.t")


def dia_local(ts: pd.Series, zona: str) -> pd.Series:
    """El día del calendario de cada instante visto desde una zona. Los ts guardados están en UTC, sin zona."""
    return ts.dt.tz_localize("UTC").dt.tz_convert(zona).dt.tz_localize(None).dt.floor("D")


def _eventos(df: pd.DataFrame, zona: str) -> pd.DataFrame:
    e = df[["userId", "movieId", "rating", "ts"]].copy()
    e["ts"] = e["ts"].astype("datetime64[us]")
    e["dia"] = dia_local(e["ts"], zona)
    return e


def _consultas(q: pd.DataFrame, zona: str) -> pd.DataFrame:
    q = q[["qid", "userId", "t"]].copy()
    q["t"] = q["t"].astype("datetime64[us]")
    q["dia"] = dia_local(q["t"], zona)
    return q


def generos_de(peliculas: pd.DataFrame) -> pd.DataFrame:
    g = peliculas[["movieId", "generos"]].explode("generos").dropna()
    return g.rename(columns={"generos": "genero"}).reset_index(drop=True)


def armar(eventos: pd.DataFrame, peliculas: pd.DataFrame, consultas: pd.DataFrame,
          zona: str = config.ZONA_LOTE, fuga: bool = False, todo: pd.DataFrame | None = None,
          c: int = config.CANDIDATOS) -> pd.DataFrame:
    """Una fila por (consulta, candidato), ordenadas por qid y por posición de candidato."""
    if fuga and todo is None:
        raise ValueError("la versión con fuga necesita todo: los eventos de entrenamiento y de prueba juntos")
    con = duckdb.connect()
    try:
        con.register("eventos", _eventos(eventos, zona))
        con.register("consultas", _consultas(consultas, zona))
        con.register("generos", generos_de(peliculas))
        if fuga:
            con.register("todo", _eventos(todo, zona))
        params = {"umbral": config.UMBRAL_POSITIVO, "ventana": config.VENTANA_DIAS, "c": c}
        return con.execute(sql(fuga), params).df()
    finally:
        con.close()


def etiquetar(filas: pd.DataFrame, etiquetas: pd.DataFrame) -> pd.DataFrame:
    """y = 1 si la persona calificó con 4 o más ese candidato después de t."""
    e = etiquetas.assign(y=1)
    out = filas.merge(e, on=["qid", "movieId"], how="left")
    out["y"] = out["y"].fillna(0).astype("int8")
    return out
