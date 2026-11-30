"""Que 0.3 quiera decir 3 de cada 10: regresión isotónica sobre las consultas apartadas, y cómo medirlo."""
import json

import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression

from reco import config


def ajustar(p, y) -> dict:
    """La curva isotónica como dos listas de puntos: se guarda en JSON y se aplica con np.interp."""
    iso = IsotonicRegression(y_min=0.0, y_max=1.0, increasing=True, out_of_bounds="clip")
    iso.fit(np.asarray(p, dtype=float), np.asarray(y, dtype=float))
    return {"x": iso.X_thresholds_.tolist(), "y": iso.y_thresholds_.tolist()}


def aplicar(curva: dict, p) -> np.ndarray:
    return np.interp(np.asarray(p, dtype=float), curva["x"], curva["y"])


def log_loss(p, y, eps: float = 1e-15) -> float:
    p = np.clip(np.asarray(p, dtype=float), eps, 1 - eps)
    y = np.asarray(y, dtype=float)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def _cubetas(p: np.ndarray, n: int) -> np.ndarray:
    return np.minimum((p * n).astype(int), n - 1)


def ece(p, y, cubetas: int = 10) -> float:
    """Error de calibración esperado: la distancia entre lo predicho y lo observado, cubeta por cubeta."""
    p, y = np.asarray(p, dtype=float), np.asarray(y, dtype=float)
    c = _cubetas(p, cubetas)
    total = 0.0
    for b in np.unique(c):
        m = c == b
        total += m.mean() * abs(p[m].mean() - y[m].mean())
    return float(total)


def fiabilidad(p, y, cubetas: int = 10) -> pd.DataFrame:
    p, y = np.asarray(p, dtype=float), np.asarray(y, dtype=float)
    df = pd.DataFrame({"cubeta": _cubetas(p, cubetas), "p": p, "y": y})
    t = df.groupby("cubeta").agg(filas=("y", "size"), predicho=("p", "mean"), observado=("y", "mean"))
    t.index = [f"{b / cubetas:.1f}-{(b + 1) / cubetas:.1f}" for b in t.index]
    return t


def ruta(modo: str):
    return config.MODELOS / modo / "isotonica.json"


def guardar(modo: str, curva: dict) -> None:
    ruta(modo).write_text(json.dumps(curva), encoding="utf-8")
    print(f"\ncurva isotónica con {len(curva['x'])} puntos en {ruta(modo)}")


def cargar(modo: str) -> dict:
    return json.loads(ruta(modo).read_text(encoding="utf-8"))
