"""Quién ve qué: un hash estable del usuario y del nombre del experimento."""
from hashlib import sha256

BUCKETS = 1000


def bucket(usuario: str, experimento: str) -> int:
    crudo = sha256(f"{experimento}:{usuario}".encode()).digest()
    return int.from_bytes(crudo[:8], "big") % BUCKETS


def variante(usuario: str, experimento: str, trafico: int = 100) -> str | None:
    """Los primeros `trafico` buckets entran: la mitad a cada grupo."""
    b = bucket(usuario, experimento)
    if b >= trafico:
        return None
    return "control" if b < trafico // 2 else "tratamiento"
