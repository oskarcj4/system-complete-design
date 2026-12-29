"""IPS y SNIPS: estimar una política con los registros de otra."""
from dataclasses import dataclass

import numpy as np


@dataclass
class Estimacion:
    ips: float
    snips: float
    bajo: float           # intervalo del 95 % de SNIPS, por bootstrap
    alto: float
    peso_maximo: float
    muestra_efectiva: float
    filas_utiles: int


def pesos(prob_nueva: np.ndarray, propension: np.ndarray,
          tope: float | None = None) -> np.ndarray:
    if np.any(propension <= 0):
        raise ValueError("hay propensiones en cero o negativas")
    w = prob_nueva / propension
    return w if tope is None else np.minimum(w, tope)


def ips(recompensa: np.ndarray, w: np.ndarray) -> float:
    return float(np.mean(w * recompensa))


def snips(recompensa: np.ndarray, w: np.ndarray) -> float:
    total = w.sum()
    return float(np.dot(w, recompensa) / total) if total > 0 else 0.0


def muestra_efectiva(w: np.ndarray) -> float:
    """(suma de pesos)^2 / suma de cuadrados."""
    cuadrados = float(np.sum(w**2))
    return float(w.sum()) ** 2 / cuadrados if cuadrados > 0 else 0.0


def estimar(recompensa: np.ndarray, prob_nueva: np.ndarray,
            propension: np.ndarray, tope: float | None = None,
            remuestras: int = 1000, semilla: int = 0) -> Estimacion:
    w = pesos(prob_nueva, propension, tope)
    rng = np.random.default_rng(semilla)
    n = len(w)
    valores = []
    for _ in range(remuestras):
        i = rng.integers(0, n, n)
        valores.append(snips(recompensa[i], w[i]))
    bajo, alto = np.percentile(valores, [2.5, 97.5])
    return Estimacion(ips(recompensa, w), snips(recompensa, w),
                      float(bajo), float(alto), float(w.max()),
                      muestra_efectiva(w), int(np.count_nonzero(w)))
