"""Lee los CSV de Open Bandit Dataset y conserva cuatro columnas."""
import csv
from dataclasses import dataclass
from pathlib import Path

import numpy as np


@dataclass
class Registro:
    item: np.ndarray
    posicion: np.ndarray
    clic: np.ndarray
    propension: np.ndarray

    def __len__(self) -> int:
        return len(self.item)

    def tramo(self, desde: int, hasta: int) -> "Registro":
        return Registro(*(v[desde:hasta] for v in (
            self.item, self.posicion, self.clic, self.propension)))


def leer(ruta: Path) -> Registro:
    """Las filas salen ordenadas por timestamp."""
    with open(ruta, newline="", encoding="utf-8") as f:
        filas = sorted(csv.DictReader(f), key=lambda r: r["timestamp"])
    if not filas:
        raise ValueError(f"{ruta} no tiene filas")
    faltan = {"item_id", "position", "click", "propensity_score"} - set(filas[0])
    if faltan:
        raise ValueError(f"a {ruta} le faltan las columnas {sorted(faltan)}")
    return Registro(
        np.array([int(r["item_id"]) for r in filas]),
        np.array([int(r["position"]) for r in filas]),
        np.array([float(r["click"]) for r in filas]),
        np.array([float(r["propensity_score"]) for r in filas]),
    )


def ruta_de(carpeta: Path, politica: str, campana: str = "all") -> Path:
    return carpeta / politica / campana / f"{campana}.csv"
