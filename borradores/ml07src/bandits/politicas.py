"""Las políticas: azar, codicioso, epsilon-greedy, UCB1 y Thompson."""

import numpy as np

from bandits import config


class Politica:
    """Lleva dos conteos por brazo: impresiones y clics."""

    nombre = "base"

    def __init__(self, brazos, descuento=1.0):
        self.n = np.zeros(brazos)
        self.c = np.zeros(brazos)
        self.descuento = descuento

    def ver(self, brazo):
        """Se mostró el brazo. Con descuento < 1, lo viejo pesa cada vez menos."""
        self.n *= self.descuento
        self.c *= self.descuento
        self.n[brazo] += 1

    def clic(self, brazo):
        self.c[brazo] += 1

    def estimaciones(self):
        return self.c / np.maximum(self.n, 1)

    def elegir(self, rng):
        raise NotImplementedError

    def propensiones(self, rng):
        """La probabilidad de elegir cada brazo en el estado de ahora."""
        p = np.zeros(len(self.n))
        p[self.elegir(rng)] = 1.0
        return p


class Azar(Politica):
    """La primera línea base: un A/B/C fijo."""

    nombre = "azar"

    def elegir(self, rng):
        return int(rng.integers(len(self.n)))

    def propensiones(self, rng):
        return np.full(len(self.n), 1 / len(self.n))


class Codicioso(Politica):
    """La segunda línea base: probar un poco y quedarse con el mejor."""

    nombre = "codicioso"

    def __init__(self, brazos, descuento=1.0, calentamiento=config.CALENTAMIENTO):
        super().__init__(brazos, descuento)
        self.calentamiento = calentamiento

    def elegir(self, rng):
        cortos = np.flatnonzero(self.n < self.calentamiento)
        if cortos.size:
            return int(cortos[0])
        return int(np.argmax(self.estimaciones()))


class EpsilonGreedy(Politica):
    nombre = "epsilon"

    def __init__(self, brazos, descuento=1.0, epsilon=config.EPSILON):
        super().__init__(brazos, descuento)
        self.epsilon = epsilon

    def elegir(self, rng):
        if rng.random() < self.epsilon:
            return int(rng.integers(len(self.n)))
        return int(np.argmax(self.estimaciones()))

    def propensiones(self, rng):
        p = np.full(len(self.n), self.epsilon / len(self.n))
        p[np.argmax(self.estimaciones())] += 1 - self.epsilon
        return p


class UCB1(Politica):
    nombre = "ucb1"

    def puntajes(self):
        total = max(self.n.sum(), 1)
        bono = np.sqrt(2 * np.log(total) / np.maximum(self.n, 1e-9))
        return np.where(self.n > 0, self.estimaciones() + bono, np.inf)

    def elegir(self, rng):
        return int(np.argmax(self.puntajes()))


class Thompson(Politica):
    nombre = "thompson"

    def sortear(self, rng, veces=None):
        """Una muestra (o varias filas) de la Beta de cada brazo."""
        a = 1 + self.c
        b = 1 + np.maximum(self.n - self.c, 0)
        forma = None if veces is None else (veces, len(self.n))
        return rng.beta(a, b, size=forma)

    def elegir(self, rng):
        return int(np.argmax(self.sortear(rng)))

    def propensiones(self, rng, muestras=config.MUESTRAS_PROPENSION):
        """No hay fórmula cerrada: se sortea muchas veces y se cuenta quién gana."""
        ganadores = np.argmax(self.sortear(rng, muestras), axis=1)
        veces = np.bincount(ganadores, minlength=len(self.n))
        # Sumar 1 evita una propensión 0 en un brazo que igual podría salir.
        return (veces + 1) / (muestras + len(self.n))


POLITICAS = {p.nombre: p for p in (Azar, Codicioso, EpsilonGreedy, UCB1, Thompson)}


def crear(nombre, brazos, descuento=1.0):
    if nombre not in POLITICAS:
        raise ValueError(f"política desconocida: {nombre}")
    return POLITICAS[nombre](brazos, descuento)
