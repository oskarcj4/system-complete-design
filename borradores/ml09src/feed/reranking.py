"""El último paso: que la página no sea seis veces lo mismo. Es MMR con similitud de géneros."""


def jaccard(a: list[str], b: list[str]) -> float:
    """Géneros en común dividido por géneros en total."""
    x, y = set(a), set(b)
    return len(x & y) / len(x | y) if x | y else 0.0


def normalizar(puntajes: list[float]) -> list[float]:
    """Lleva los puntajes a 0..1 para poder restarles una similitud."""
    if not puntajes:
        return []
    lo, hi = min(puntajes), max(puntajes)
    return [1.0] * len(puntajes) if hi == lo else [(p - lo) / (hi - lo) for p in puntajes]


def mmr(items: list[tuple[int, float]], generos: dict[int, list[str]], k: int, lam: float = 0.7) -> list[int]:
    """Elige de a uno: lam * relevancia - (1 - lam) * parecido con lo ya elegido."""
    ids = [m for m, _ in items]
    rel = dict(zip(ids, normalizar([p for _, p in items])))
    elegidos: list[int] = []
    pendientes = list(ids)
    while pendientes and len(elegidos) < k:
        def valor(m: int) -> float:
            parecido = max((jaccard(generos.get(m, []), generos.get(e, [])) for e in elegidos), default=0.0)
            return lam * rel[m] - (1 - lam) * parecido
        mejor = max(pendientes, key=valor)
        elegidos.append(mejor)
        pendientes.remove(mejor)
    return elegidos
