"""La misma comparación con muchas semillas: una sola corrida no dice nada."""

import csv
from dataclasses import dataclass

import numpy as np

from bandits import config
from bandits.entorno import Entorno
from bandits.politicas import crear
from bandits.simular import correr


@dataclass
class Resumen:
    politica: str
    finales: np.ndarray   # el arrepentimiento final de cada semilla
    mejor: np.ndarray     # la parte de las impresiones que fue al mejor brazo

    def fila(self):
        bajo, medio, alto = np.percentile(self.finales, [10, 50, 90])
        return {
            "politica": self.politica,
            "media": round(float(self.finales.mean()), 1),
            "p10": round(float(bajo), 1),
            "mediana": round(float(medio), 1),
            "p90": round(float(alto), 1),
            "al_mejor": round(float(self.mejor.mean()), 3),
        }


def muchas(nombre, semillas, n=config.IMPRESIONES, ctr=config.CTR, cambio=None,
           retraso=0, modo="esperar", descuento=1.0):
    finales, mejor = [], []
    for semilla in semillas:
        entorno = Entorno(ctr, n, semilla, cambio)
        politica = crear(nombre, entorno.brazos, descuento)
        corrida = correr(politica, entorno, semilla, retraso, modo)
        finales.append(corrida.arrepentimiento)
        al_final = int(np.argmax(entorno.tabla[-1]))
        mejor.append(corrida.jugadas[al_final] / n)
    return Resumen(nombre, np.array(finales), np.array(mejor))


def diferencia(a, b):
    """Media de a menos b semilla por semilla, con su intervalo del 95 %."""
    d = a.finales - b.finales
    error = d.std(ddof=1) / np.sqrt(len(d))
    media = float(d.mean())
    return media, media - 1.96 * float(error), media + 1.96 * float(error)


def tabla(resumenes):
    filas = [r.fila() for r in resumenes]
    columnas = list(filas[0])
    lineas = ["".join(f"{c:>12}" for c in columnas)]
    for fila in filas:
        lineas.append("".join(f"{fila[c]:>12}" for c in columnas))
    return "\n".join(lineas)


def guardar(resumenes, nombre):
    config.DATOS.mkdir(parents=True, exist_ok=True)
    ruta = config.DATOS / f"{nombre}.csv"
    filas = [r.fila() for r in resumenes]
    with ruta.open("w", newline="", encoding="utf-8") as f:
        escritor = csv.DictWriter(f, fieldnames=list(filas[0]))
        escritor.writeheader()
        escritor.writerows(filas)
    return ruta
