"""CUPED: restar lo que cada usuario iba a hacer igual."""
import numpy as np


def theta(y: np.ndarray, x: np.ndarray) -> float:
    """cov(x, y) / var(x), con los dos grupos juntos."""
    var = np.var(x, ddof=1)
    if var == 0:
        return 0.0
    return float(np.cov(x, y, ddof=1)[0, 1] / var)


def ajustar(y: np.ndarray, x: np.ndarray, t: float,
            media_x: float) -> np.ndarray:
    """x se mide antes de asignar; t y media_x salen de todos los usuarios."""
    return y - t * (x - media_x)


def ajustar_grupos(yc, xc, yt, xt):
    y = np.concatenate([yc, yt])
    x = np.concatenate([xc, xt])
    t = theta(y, x)
    media = float(x.mean())
    return ajustar(yc, xc, t, media), ajustar(yt, xt, t, media), t
