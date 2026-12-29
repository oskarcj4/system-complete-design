"""Bandit contextual: LinUCB con un modelo lineal por brazo (M47, sección 47.6)."""

import numpy as np

from bandits import config

THETA = np.array(config.THETA)


def contexto(rng):
    """[1, mira acción, está en el teléfono]."""
    return np.array([1.0, float(rng.random() < 0.5), float(rng.random() < 0.6)])


def ctr_real(x):
    """El CTR de cada brazo para este contexto. Solo lo usa el simulador."""
    return THETA @ x


class LinUCB:
    def __init__(self, brazos, d, alfa=config.ALFA, ridge=config.RIDGE, epsilon=0.0):
        self.inversa = np.array([np.eye(d) / ridge for _ in range(brazos)])
        self.b = np.zeros((brazos, d))
        self.alfa = alfa
        self.epsilon = epsilon

    def puntajes(self, x):
        theta = np.einsum("kij,kj->ki", self.inversa, self.b)
        duda = np.sqrt(np.einsum("i,kij,j->k", x, self.inversa, x))
        return theta @ x + self.alfa * duda

    def propensiones(self, x):
        k = len(self.b)
        p = np.full(k, self.epsilon / k)
        p[np.argmax(self.puntajes(x))] += 1 - self.epsilon
        return p

    def aprender(self, brazo, x, clic):
        # Sherman-Morrison: actualiza la inversa de A + x xᵀ sin invertir de nuevo.
        inv = self.inversa[brazo]
        v = inv @ x
        self.inversa[brazo] = inv - np.outer(v, v) / (1 + x @ v)
        self.b[brazo] += clic * x


def correr_contextual(politica, n, semilla, anotar=None):
    """Arrepentimiento acumulado contra el mejor brazo de cada contexto."""
    rng = np.random.default_rng([semilla, 1])
    mundo = np.random.default_rng([semilla, 0])
    perdida = np.zeros(n)
    for t in range(n):
        x = contexto(mundo)
        suerte = mundo.random(len(THETA))
        p = politica.propensiones(x)
        brazo = int(rng.choice(len(THETA), p=p))
        real = ctr_real(x)
        clic = int(suerte[brazo] < real[brazo])
        if anotar is not None:
            anotar(t, x, brazo, float(p[brazo]), clic)
        politica.aprender(brazo, x, clic)
        perdida[t] = real.max() - real[brazo]
    return np.cumsum(perdida)


class SinContexto:
    """Thompson que ignora x, con la misma forma que LinUCB."""

    def __init__(self, brazos, semilla):
        self.clics = np.zeros(brazos)
        self.vistas = np.zeros(brazos)
        self.rng = np.random.default_rng([semilla, 3])

    def propensiones(self, x):
        sorteo = self.rng.beta(1 + self.clics, 1 + self.vistas - self.clics)
        p = np.zeros(len(self.clics))
        p[np.argmax(sorteo)] = 1.0   # la elección ya sorteada, no su probabilidad
        return p

    def aprender(self, brazo, x, clic):
        self.vistas[brazo] += 1
        self.clics[brazo] += clic


class AlAzar:
    def __init__(self, brazos):
        self.brazos = brazos

    def propensiones(self, x):
        return np.full(self.brazos, 1 / self.brazos)

    def aprender(self, brazo, x, clic):
        pass
