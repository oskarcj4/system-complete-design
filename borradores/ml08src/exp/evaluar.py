"""Dos preguntas con respuesta conocida, para ver cuánto acierta IPS."""
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from exp import ips, obd, politicas


@dataclass
class Fila:
    politica: str
    estimado: ips.Estimacion
    medido: float          # lo que pasó de verdad en el registro al azar
    medido_filas: int


def evaluar(carpeta: Path, campana: str = "all",
            tope: float | None = None) -> tuple[list[Fila], int]:
    azar = obd.leer(obd.ruta_de(carpeta, "random", campana))
    bts = obd.leer(obd.ruta_de(carpeta, "bts", campana))
    n_items = int(max(azar.item.max(), bts.item.max())) + 1
    mitad = len(azar) // 2
    antes, despues = azar.tramo(0, mitad), azar.tramo(mitad, len(azar))
    popular = politicas.mas_popular(antes)

    uniforme = ips.estimar(bts.clic, politicas.prob_uniforme(bts, n_items),
                           bts.propension, tope)
    fija = ips.estimar(bts.clic, politicas.prob_fija(bts, popular),
                       bts.propension, tope)
    del_popular = despues.clic[despues.item == popular]
    return [
        Fila("al azar", uniforme, float(azar.clic.mean()), len(azar)),
        Fila(f"siempre el ítem {popular}", fija,
             float(np.mean(del_popular)) if len(del_popular) else float("nan"),
             len(del_popular)),
    ], len(bts)
