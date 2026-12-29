"""Cuatro fallas a propósito: recompensa tardía, CTR que cambia, una semilla y propensión."""

import sys

import numpy as np

from bandits import config, registro, varias


def tardia():
    """El clic tarda hasta 2 000 impresiones. Tres formas de contabilizarlo."""
    for modo in ("esperar", "contar_ya", "al_llegar"):
        r = varias.muchas("thompson", range(10), retraso=2_000, modo=modo).fila()
        print(f"{modo:<10} arrepentimiento medio {r['media']:>8}   al mejor {r['al_mejor']}")
    r = varias.muchas("thompson", range(10)).fila()
    print(f"{'sin retraso':<10} arrepentimiento medio {r['media']:>8}   al mejor {r['al_mejor']}")


def cambio():
    """A mitad de camino, la miniatura 1 pasa a ser la mejor."""
    nuevo = (20_000 // 2, (0.090, 0.050, 0.065))
    for nombre, descuento in (("sin descuento", 1.0), ("con descuento", 0.999)):
        r = varias.muchas("thompson", range(10), n=20_000, cambio=nuevo,
                          descuento=descuento).fila()
        print(f"{nombre}: arrepentimiento medio {r['media']}, "
              f"al brazo que termina mejor {r['al_mejor']}")


def semilla():
    """Quién gana entre epsilon y codicioso, semilla por semilla."""
    a = varias.muchas("epsilon", range(30), n=3_000)
    b = varias.muchas("codicioso", range(30), n=3_000)
    gana = int((a.finales < b.finales).sum())
    print(f"epsilon pierde menos en {gana} de 30 semillas; codicioso, en {30 - gana}")
    media, bajo, alto = varias.diferencia(a, b)
    print(f"diferencia media {media:+.1f} clics, intervalo [{bajo:+.1f}, {alto:+.1f}]")


def propension():
    """El mismo log, con la propensión registrada y sin ella."""
    ruta = registro.registrar(config.DATOS / "falla.jsonl", 50_000, 0, config.EPSILON)
    filas = registro.leer(ruta)
    # Sin la columna, lo único que queda es suponer: la frecuencia global del brazo.
    frecuencia = np.bincount([f["brazo"] for f in filas], minlength=3) / len(filas)
    supuestas = [{**f, "propension": float(frecuencia[f["brazo"]])} for f in filas]
    print(f"{'brazo':<14}{'registrada':>12}{'supuesta':>12}{'real':>10}")
    for brazo, nombre in enumerate(config.NOMBRES):
        print(f"{nombre:<14}{registro.ips(filas, brazo):>12.4f}"
              f"{registro.ips(supuestas, brazo):>12.4f}{registro.verdad(brazo):>10.4f}")
    sin = [{k: v for k, v in filas[0].items() if k != "propension"}]
    print(registro.validar(sin)[0])


ESCENARIOS = {"tardia": tardia, "cambio": cambio, "semilla": semilla,
              "propension": propension}

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ESCENARIOS:
        sys.exit("uso: uv run python fallas.py " + " | ".join(ESCENARIOS))
    ESCENARIOS[sys.argv[1]]()
