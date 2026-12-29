"""Las tres medidas de un par, sin base de datos. Las usan Redis y las pruebas."""
import math


def puntuar(persona: int, amigos: set[int], vecinos: dict[int, set[int]],
            grados: dict[int, int]) -> dict[int, tuple[int, float]]:
    """De cada amigo de un amigo: (amigos en común, Adamic-Adar).

    vecinos[c] son los amigos leídos del intermedio c (todos o hasta el tope);
    grados[c] es su grado verdadero, que se usa aunque haya tope.
    """
    total: dict[int, tuple[int, float]] = {}
    for c, lista in vecinos.items():
        for x in lista:
            if x == persona or x in amigos:
                continue
            comunes, aa = total.get(x, (0, 0.0))
            total[x] = (comunes + 1, aa + 1.0 / math.log(grados[c]))
    return total


def jaccard(comunes: int, grado_a: int, grado_b: int) -> float:
    union = grado_a + grado_b - comunes
    return comunes / union if union else 0.0


def ordenar(puntos: dict[int, float], k: int) -> list[int]:
    """Los k de mayor puntaje; los empates, por id, para que dos corridas coincidan."""
    return sorted(puntos, key=lambda x: (-puntos[x], x))[:k]
