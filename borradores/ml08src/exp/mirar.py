"""Simulaciones A/A: no hay efecto, así que todo "ganador" es falso."""
import numpy as np


def _z(a: np.ndarray, b: np.ndarray, n: int) -> np.ndarray:
    p = (a + b) / (2 * n)
    se = np.sqrt(2 * p * (1 - p) / n)
    return np.abs(a - b) / n / np.where(se == 0, np.inf, se)


def falsos_positivos(miradas: int, repeticiones: int, tasa: float,
                     usuarios_por_mirada: int, semilla: int
                     ) -> tuple[float, float]:
    """Fracción de A/A que cruzan z = 1.96: mirando siempre, y solo al final."""
    rng = np.random.default_rng(semilla)
    forma = (repeticiones, miradas)
    a = rng.binomial(usuarios_por_mirada, tasa, forma).cumsum(axis=1)
    b = rng.binomial(usuarios_por_mirada, tasa, forma).cumsum(axis=1)
    n = usuarios_por_mirada * np.arange(1, miradas + 1)
    cruza = _z(a, b, n) > 1.96
    return float(cruza.any(axis=1).mean()), float(cruza[:, -1].mean())
