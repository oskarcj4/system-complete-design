"""Una tienda de mentira con usuarios muy distintos entre sí.

Los supuestos son de la guía, no de ninguna tienda real.
"""
from dataclasses import dataclass

import numpy as np


@dataclass
class Grupo:
    visitas: np.ndarray   # usuarios x días
    compras: np.ndarray   # usuarios x días
    antes: np.ndarray     # compras de cada usuario antes del experimento


@dataclass
class Mundo:
    usuarios: int = 20_000       # por grupo
    dias: int = 14
    tasa: float = 0.05           # probabilidad media de comprar en una visita
    efecto: float = 0.0          # suma a la probabilidad, para siempre
    novedad: float = 0.0         # suma extra el primer día
    dias_novedad: float = 3.0    # cuánto tarda en apagarse
    perdidos: float = 0.0        # fracción del tratamiento que no se registra


def efecto_del_dia(m: Mundo, dia: int) -> float:
    return m.efecto + m.novedad * float(np.exp(-dia / m.dias_novedad))


def _grupo(m: Mundo, tratado: bool, rng: np.random.Generator) -> Grupo:
    gusto = rng.beta(0.5, 0.5 / m.tasa - 0.5, size=m.usuarios)
    ritmo = rng.gamma(1.0, 0.5, size=m.usuarios)   # visitas por día
    antes = rng.binomial(rng.poisson(ritmo * 28), gusto)
    visitas = rng.poisson(ritmo[:, None], size=(m.usuarios, m.dias))
    compras = np.zeros_like(visitas)
    for dia in range(m.dias):
        extra = efecto_del_dia(m, dia) if tratado else 0.0
        compras[:, dia] = rng.binomial(visitas[:, dia],
                                       np.clip(gusto + extra, 0, 1))
    if tratado and m.perdidos > 0:
        # Se pierden sobre todo los más activos: por ejemplo, un filtro
        # de bots que solo corre en la variante nueva.
        peso = ritmo / ritmo.sum()
        fuera = rng.choice(m.usuarios, int(m.usuarios * m.perdidos),
                           replace=False, p=peso)
        queda = np.ones(m.usuarios, dtype=bool)
        queda[fuera] = False
        return Grupo(visitas[queda], compras[queda], antes[queda])
    return Grupo(visitas, compras, antes)


def simular(m: Mundo, semilla: int) -> tuple[Grupo, Grupo]:
    rng = np.random.default_rng(semilla)
    return _grupo(m, False, rng), _grupo(m, True, rng)


def por_usuario(g: Grupo) -> np.ndarray:
    return g.compras.sum(axis=1).astype(float)


def por_dia(c: Grupo, t: Grupo) -> list[float]:
    """Compras por usuario, tratamiento menos control, día por día."""
    return [float(t.compras[:, d].mean() - c.compras[:, d].mean())
            for d in range(c.compras.shape[1])]
