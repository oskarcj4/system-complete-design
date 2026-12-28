"""Las cuatro fallas: uv run python fallas.py mirar|srm|unidad|pesos"""
import sys

import numpy as np

from exp import ips
from exp.estadistica import (comparar_razon, ingenua_y_se, razon_y_se, srm,
                             comparar)
from exp.mirar import falsos_positivos
from exp.simulador import Mundo, por_usuario, simular


def mirar() -> None:
    cada_dia, al_final = falsos_positivos(14, 4000, 0.05, 2000, semilla=1)
    print(f"A/A mirando cada día : {cada_dia:.1%} de falsos ganadores")
    print(f"A/A mirando al final : {al_final:.1%}")


def roto() -> None:
    for perdidos in (0.0, 0.05):
        c, t = simular(Mundo(perdidos=perdidos), semilla=1)
        chi2, p = srm(len(c.antes), len(t.antes))
        d = comparar(por_usuario(c), por_usuario(t))
        print(f"perdidos {perdidos:.0%}: {len(c.antes)} contra {len(t.antes)},"
              f" chi2 {chi2:.1f}, p {p:.2g}; diferencia {d.diferencia:+.4f}")


def unidad(repeticiones: int = 200) -> None:
    mal = bien = 0
    for semilla in range(repeticiones):
        c, t = simular(Mundo(usuarios=2000), semilla)   # A/A
        pares = [(g.compras.sum(axis=1), g.visitas.sum(axis=1)) for g in (c, t)]
        mal += comparar_razon(*pares, se=ingenua_y_se).p < 0.05
        bien += comparar_razon(*pares, se=razon_y_se).p < 0.05
    print(f"por visita como si fueran personas: {mal / repeticiones:.1%}")
    print(f"método delta por usuario          : {bien / repeticiones:.1%}")


def registro_sesgado(n: int, semilla: int):
    """La política vieja casi nunca muestra el ítem 1."""
    rng = np.random.default_rng(semilla)
    prob = np.array([0.999, 0.001])
    ctr = np.array([0.05, 0.08])
    item = rng.choice(2, n, p=prob)
    clic = (rng.random(n) < ctr[item]).astype(float)
    return item, clic, prob[item]


def pesos() -> None:
    print("valor real de 'siempre el ítem 1': 0.08000")
    for semilla in range(5):
        item, clic, p = registro_sesgado(20_000, semilla)
        nueva = (item == 1).astype(float)
        for tope in (None, 100.0):
            e = ips.estimar(clic, nueva, p, tope, remuestras=200)
            print(f"semilla {semilla}, tope {tope}: IPS {e.ips:.4f}, "
                  f"SNIPS {e.snips:.4f}, filas útiles {e.filas_utiles}, "
                  f"peso máximo {e.peso_maximo:.0f}")


FALLAS = {"mirar": mirar, "srm": roto, "unidad": unidad, "pesos": pesos}

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in FALLAS:
        sys.exit(__doc__)
    FALLAS[sys.argv[1]]()
