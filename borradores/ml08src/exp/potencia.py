"""Cuántos usuarios por grupo hacen falta antes de empezar un A/B."""
from math import ceil, sqrt

from scipy.stats import norm


def regla_16(varianza: float, delta: float) -> float:
    """n por grupo con alfa = 0.05 a dos colas y potencia del 80 %."""
    return 16 * varianza / delta**2


def n_medias(varianza: float, delta: float, alfa: float = 0.05,
             potencia: float = 0.8) -> int:
    """Lo mismo sin redondear 15.7 a 16, para cualquier alfa y potencia."""
    z = norm.ppf(1 - alfa / 2) + norm.ppf(potencia)
    return ceil(2 * z**2 * varianza / delta**2)


def n_proporciones(p: float, delta: float, alfa: float = 0.05,
                   potencia: float = 0.8) -> int:
    """Dos tasas: la varianza de cada grupo se calcula por separado."""
    q = p + delta
    medio = (p + q) / 2
    z_alfa = norm.ppf(1 - alfa / 2)
    z_beta = norm.ppf(potencia)
    bajo_h0 = z_alfa * sqrt(2 * medio * (1 - medio))
    bajo_h1 = z_beta * sqrt(p * (1 - p) + q * (1 - q))
    return ceil((bajo_h0 + bajo_h1) ** 2 / delta**2)


def potencia_de(n: int, p: float, delta: float, alfa: float = 0.05) -> float:
    """Probabilidad de detectar delta con n usuarios por grupo."""
    q = p + delta
    medio = (p + q) / 2
    se_h0 = sqrt(2 * medio * (1 - medio) / n)
    se_h1 = sqrt((p * (1 - p) + q * (1 - q)) / n)
    corte = norm.ppf(1 - alfa / 2) * se_h0
    return float(norm.cdf((abs(delta) - corte) / se_h1)
                 + norm.cdf((-abs(delta) - corte) / se_h1))
