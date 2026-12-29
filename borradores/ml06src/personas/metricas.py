"""Acierto sobre las aristas escondidas, con intervalo por bootstrap."""
import random


def recall(lista: list[int], ocultas: set[int]) -> float:
    return len(set(lista) & ocultas) / len(ocultas)


def precision(lista: list[int], ocultas: set[int], k: int) -> float:
    return len(set(lista) & ocultas) / k


def media(valores: list[float]) -> float:
    return sum(valores) / len(valores)


def intervalo(valores: list[float], semilla: int = 2026,
              repeticiones: int = 2000) -> tuple[float, float]:
    """Percentiles 2.5 y 97.5 de la media de muestras con reemplazo."""
    azar = random.Random(semilla)
    n = len(valores)
    medias = sorted(media(azar.choices(valores, k=n)) for _ in range(repeticiones))
    return medias[int(0.025 * repeticiones)], medias[int(0.975 * repeticiones) - 1]


def diferencia(a: list[float], b: list[float]) -> tuple[float, float, float]:
    """Diferencia pareada a - b, persona por persona, con su intervalo."""
    d = [x - y for x, y in zip(a, b, strict=True)]
    bajo, alto = intervalo(d)
    return media(d), bajo, alto
