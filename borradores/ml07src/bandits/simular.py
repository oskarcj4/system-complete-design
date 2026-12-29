"""El bucle: elegir, mostrar, esperar el clic y aprender."""

from collections import defaultdict
from dataclasses import dataclass

import numpy as np

MODOS = ("esperar", "contar_ya", "al_llegar")


@dataclass
class Corrida:
    curva: np.ndarray   # arrepentimiento acumulado, una posición por impresión
    jugadas: np.ndarray  # impresiones por brazo
    clics: int

    @property
    def arrepentimiento(self):
        return float(self.curva[-1])


def programar(cola, t, brazo, clic, retraso, modo, rng):
    """Decide en qué impresión futura se entera la política de cada cosa."""
    llega = t + int(rng.integers(1, retraso + 1))   # el clic tarda de 1 a retraso
    cierra = t + retraso                             # "no hubo clic" se sabe al final
    if modo == "esperar":
        cola[cierra].append(("ver", brazo))
        if clic:
            cola[cierra].append(("clic", brazo))
    elif modo == "contar_ya":
        cola[t].append(("ver", brazo))
        if clic:
            cola[llega].append(("clic", brazo))
    else:                                            # al_llegar
        if clic:
            cola[llega].append(("ver", brazo))
            cola[llega].append(("clic", brazo))
        else:
            cola[cierra].append(("ver", brazo))


def aplicar(politica, sucesos):
    for que, brazo in sucesos:
        getattr(politica, que)(brazo)


def correr(politica, entorno, semilla, retraso=0, modo="esperar", anotar=None):
    """Una corrida entera. anotar, si está, recibe cada decisión antes del clic."""
    if modo not in MODOS:
        raise ValueError(f"modo desconocido: {modo}")
    rng = np.random.default_rng([semilla, 1])        # el azar de la política
    aparte = np.random.default_rng([semilla, 2])     # retrasos y propensiones
    cola = defaultdict(list)
    perdida = np.zeros(entorno.n)
    jugadas = np.zeros(entorno.brazos, dtype=int)
    clics = 0
    for t in range(entorno.n):
        aplicar(politica, cola.pop(t - 1, []))
        brazo = politica.elegir(rng)
        clic = entorno.clic(t, brazo)
        if anotar is not None:
            anotar(t, brazo, float(politica.propensiones(aparte)[brazo]), clic)
        perdida[t] = entorno.arrepentimiento(t, brazo)
        jugadas[brazo] += 1
        clics += clic
        if retraso:
            programar(cola, t, brazo, clic, retraso, modo, aparte)
            aplicar(politica, cola.pop(t, []))
        else:
            politica.ver(brazo)
            if clic:
                politica.clic(brazo)
    return Corrida(np.cumsum(perdida), jugadas, clics)
