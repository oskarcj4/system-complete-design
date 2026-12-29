"""SQLite: una exposición por usuario y cada compra una sola vez."""
import sqlite3

import numpy as np

ESQUEMA = """
CREATE TABLE IF NOT EXISTS exposiciones (
  experimento TEXT NOT NULL,
  usuario     TEXT NOT NULL,
  variante    TEXT NOT NULL CHECK (variante IN ('control', 'tratamiento')),
  PRIMARY KEY (experimento, usuario)
);
CREATE TABLE IF NOT EXISTS compras (
  evento_id   TEXT PRIMARY KEY,
  experimento TEXT NOT NULL,
  usuario     TEXT NOT NULL
);
"""


def abrir(ruta: str) -> sqlite3.Connection:
    con = sqlite3.connect(ruta, check_same_thread=False)
    con.executescript(ESQUEMA)
    return con


def exponer(con, experimento: str, usuario: str, variante: str) -> None:
    with con:
        con.execute("INSERT OR IGNORE INTO exposiciones VALUES (?, ?, ?)",
                    (experimento, usuario, variante))


def comprar(con, evento_id: str, experimento: str, usuario: str) -> bool:
    """Devuelve False si ese evento ya estaba."""
    with con:
        cur = con.execute("INSERT OR IGNORE INTO compras VALUES (?, ?, ?)",
                          (evento_id, experimento, usuario))
    return cur.rowcount == 1


def por_usuario(con, experimento: str, variante: str) -> np.ndarray:
    """Compras de cada usuario expuesto, también los que no compraron."""
    filas = con.execute(
        "SELECT COUNT(c.evento_id) FROM exposiciones e "
        "LEFT JOIN compras c ON c.experimento = e.experimento "
        "                   AND c.usuario = e.usuario "
        "WHERE e.experimento = ? AND e.variante = ? GROUP BY e.usuario",
        (experimento, variante)).fetchall()
    return np.array([f[0] for f in filas], dtype=float)
