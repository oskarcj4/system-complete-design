"""SRM, diferencia entre grupos y la varianza de una métrica por usuario."""
from dataclasses import dataclass

import numpy as np
from scipy.stats import chisquare, norm

UMBRAL_SRM = 0.001


@dataclass
class Diferencia:
    control: float
    tratamiento: float
    diferencia: float
    bajo: float
    alto: float
    p: float


def srm(control: int, tratamiento: int,
        parte_control: float = 0.5) -> tuple[float, float]:
    """chi2 y valor p del reparto observado contra el esperado."""
    total = control + tratamiento
    esperado = [total * parte_control, total * (1 - parte_control)]
    r = chisquare([control, tratamiento], esperado)
    return float(r.statistic), float(r.pvalue)


def _resultado(mc: float, sc: float, mt: float, st: float) -> Diferencia:
    d = mt - mc
    se = float(np.hypot(sc, st))
    p = 1.0 if se == 0 else float(2 * norm.sf(abs(d) / se))
    return Diferencia(mc, mt, d, d - 1.96 * se, d + 1.96 * se, p)


def media_y_se(y: np.ndarray) -> tuple[float, float]:
    """Un valor por unidad aleatorizada: aquí, por usuario."""
    return float(np.mean(y)), float(np.sqrt(np.var(y, ddof=1) / len(y)))


def razon_y_se(suma: np.ndarray, veces: np.ndarray) -> tuple[float, float]:
    """Compras por visita cuando se sorteó al usuario: método delta."""
    r = suma.sum() / veces.sum()
    resto = suma - r * veces
    se = np.sqrt(np.var(resto, ddof=1) / (len(suma) * np.mean(veces) ** 2))
    return float(r), float(se)


def ingenua_y_se(suma: np.ndarray, veces: np.ndarray) -> tuple[float, float]:
    """El error: tratar cada visita como si fuera una persona distinta."""
    n = veces.sum()
    r = suma.sum() / n
    se = np.sqrt(r * (1 - r) / (n - 1))
    return float(r), float(se)


def comparar(control: np.ndarray, tratamiento: np.ndarray) -> Diferencia:
    return _resultado(*media_y_se(control), *media_y_se(tratamiento))


def comparar_razon(c: tuple, t: tuple, se=razon_y_se) -> Diferencia:
    return _resultado(*se(*c), *se(*t))
