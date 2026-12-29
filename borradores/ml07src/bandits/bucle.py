"""El bucle de retroalimentación de M47.7: veinte ítems iguales, treinta días."""

from dataclasses import dataclass

import numpy as np

from bandits import config

MODOS = ("clics", "explorar", "posicion")


def examen(lugares):
    """La probabilidad de mirar cada lugar: 1 / log2(posición + 1)."""
    return 1 / np.log2(np.arange(1, lugares + 1) + 1)


def gini(valores):
    """0 si todos reciben lo mismo; cerca de 1 si uno se lleva todo."""
    v = np.sort(np.asarray(valores, dtype=float))
    n = len(v)
    pesos = 2 * np.arange(1, n + 1) - n - 1
    return float(pesos @ v / (n * v.sum()))


@dataclass
class Bucle:
    impresiones: np.ndarray
    clics: np.ndarray

    def resumen(self):
        parte = self.impresiones / self.impresiones.sum()
        return {
            "gini": round(gini(self.impresiones), 2),
            "top3": round(float(np.sort(parte)[-3:].sum()), 3),
            "items_con_1pct": int((parte >= 0.01).sum()),
        }


def puntajes(modo, clics, miradas, desempate):
    if modo == "posicion":
        # Clics sobre las veces que de verdad se miró, con un previo de 1 en 20.
        return (clics + 1) / (miradas + 20)
    return clics + desempate


def simular(modo, semilla, dias=config.DIAS, sesiones=config.SESIONES,
            items=config.ITEMS, lugares=config.LUGARES, explora=0.1):
    if modo not in MODOS:
        raise ValueError(f"modo desconocido: {modo}")
    rng = np.random.default_rng(semilla)
    mira = examen(lugares)
    desempate = 0.5 * rng.random(items)
    impresiones = np.zeros(items)
    clics = np.zeros(items)
    miradas = np.zeros(items)
    for _ in range(dias * sesiones):
        orden = np.argsort(-puntajes(modo, clics, miradas, desempate), kind="stable")
        lista = orden[:lugares].copy()
        if modo != "clics":
            for lugar in np.flatnonzero(rng.random(lugares) < explora):
                candidato = rng.integers(items)
                if candidato not in lista:
                    lista[lugar] = candidato
        impresiones[lista] += 1
        miradas[lista] += mira
        clics[lista] += rng.random(lugares) < config.CTR_ITEM * mira
    return Bucle(impresiones, clics)
