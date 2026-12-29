"""El estado de una persona y de una película, cómo lo cambia un evento y qué features salen de él.

Lo usan el entrenamiento (en memoria) y el consumidor de eventos (en Redis), así que las dos partes
calculan lo mismo. Es la defensa contra la distorsión entre entrenamiento y servicio.
"""
from dataclasses import dataclass, field

from feed import config

NOMBRES = ["popularidad", "media_item", "n_usuario", "media_usuario", "afinidad", "item_item", "coseno", "de_populares"]


@dataclass
class Usuario:
    n: int = 0
    suma: float = 0.0
    recientes: list[int] = field(default_factory=list)   # positivos, el más nuevo primero
    vistos: set[int] = field(default_factory=set)
    generos: dict[str, int] = field(default_factory=dict)


@dataclass
class Item:
    n: int = 0
    suma: float = 0.0
    positivos: int = 0


def aplicar(u: Usuario, i: Item, movie_id: int, rating: float, generos: list[str]) -> None:
    """Cambia los dos estados con un evento."""
    u.n += 1
    u.suma += rating
    u.vistos.add(movie_id)
    i.n += 1
    i.suma += rating
    if rating >= config.UMBRAL_POSITIVO:
        i.positivos += 1
        u.recientes = [movie_id] + [m for m in u.recientes if m != movie_id][: config.RECIENTES - 1]
        for g in generos:
            u.generos[g] = u.generos.get(g, 0) + 1


def fila(u: Usuario, i: Item, generos: list[str], puntajes: dict[str, float]) -> list[float]:
    """Una fila para el ranker, en el orden de NOMBRES. puntajes trae lo que dijo cada fuente."""
    total = sum(u.generos.values())
    afinidad = max((u.generos.get(g, 0) / total for g in generos), default=0.0) if total else 0.0
    return [float(i.positivos), i.suma / i.n if i.n else 0.0, float(u.n), u.suma / u.n if u.n else 0.0, afinidad,
            puntajes.get("item_item", 0.0), puntajes.get("vectorial", 0.0), 1.0 if "popular" in puntajes else 0.0]
