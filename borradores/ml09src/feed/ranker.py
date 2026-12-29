"""El ranker: cargar, puntuar y decidir quién recibe el modelo nuevo."""
import hashlib
import time

import lightgbm as lgb
import numpy as np

from feed import config, features


def grupo(user_id: int) -> int:
    """Un número de 0 a 99 que no cambia entre requests ni entre réplicas."""
    return int(hashlib.sha256(f"ranker:{user_id}".encode()).hexdigest()[:8], 16) % 100


def version_para(user_id: int, pct: int, hay_v2: bool) -> str:
    return "v2" if hay_v2 and grupo(user_id) < pct else "v1"


def ruta(version: str):
    return config.MODELOS / f"ranker-{version}.txt"


class Ranker:
    def __init__(self, modelos: dict, demora_ms: int = 0):
        self.modelos = modelos
        self.demora_ms = demora_ms

    @classmethod
    def cargar(cls) -> "Ranker":
        if not ruta("v1").exists():
            raise FileNotFoundError(f"falta {ruta('v1')}: corre uv run feed entrenar")
        modelos = {v: lgb.Booster(model_file=str(ruta(v))) for v in ("v1", "v2") if ruta(v).exists()}
        return cls(modelos, config.RANKER_DEMORA_MS)

    def puntuar(self, filas: list[list[float]], version: str) -> list[float]:
        if self.demora_ms:
            time.sleep(self.demora_ms / 1000)
        x = np.asarray(filas, dtype=float).reshape(-1, len(features.NOMBRES))
        return [float(p) for p in self.modelos[version].predict(x, num_threads=1)]
