"""El log de decisiones, con la propensión, y lo que se puede calcular con él."""

import json

import numpy as np

from bandits import config
from bandits.contextual import LinUCB, THETA, contexto, correr_contextual, ctr_real

CAMPOS = ("t", "politica", "semilla", "contexto", "brazo", "propension", "clic")


def registrar(ruta, n, semilla, epsilon):
    """Corre LinUCB con un piso de exploración y escribe una línea JSON por decisión."""
    politica = LinUCB(len(THETA), 3, epsilon=epsilon)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("w", encoding="utf-8") as f:
        def anotar(t, x, brazo, propension, clic):
            fila = dict(zip(CAMPOS, (t, f"linucb-eps{epsilon}", semilla,
                                     x.tolist(), brazo, propension, clic)))
            f.write(json.dumps(fila) + "\n")

        correr_contextual(politica, n, semilla, anotar)
    return ruta


def leer(ruta):
    with ruta.open(encoding="utf-8") as f:
        return [json.loads(linea) for linea in f]


def validar(filas):
    """Devuelve los problemas del log. Una lista vacía es lo que se quiere."""
    problemas = []
    for i, fila in enumerate(filas):
        faltan = [c for c in CAMPOS if c not in fila]
        if faltan:
            problemas.append(f"fila {i}: faltan {', '.join(faltan)}")
        elif not 0 < fila["propension"] <= 1:
            problemas.append(f"fila {i}: propensión fuera de (0, 1]: {fila['propension']}")
    return problemas


def ingenuo(filas, brazo):
    """El CTR de las filas donde se mostró ese brazo."""
    clics = [f["clic"] for f in filas if f["brazo"] == brazo]
    return float(np.mean(clics)) if clics else 0.0


def ips(filas, brazo):
    """El CTR que tendría «mostrar siempre este brazo»: cada acierto pesa 1 / propensión."""
    total = sum(f["clic"] / f["propension"] for f in filas if f["brazo"] == brazo)
    return total / len(filas)


def verdad(brazo, muestras=200_000, semilla=0):
    """El valor real, que solo se puede saber porque el mundo es simulado."""
    rng = np.random.default_rng(semilla)
    return float(np.mean([ctr_real(contexto(rng))[brazo] for _ in range(muestras)]))


def informe(ruta):
    filas = leer(ruta)
    problemas = validar(filas)
    if problemas:
        raise ValueError("log inválido: " + "; ".join(problemas[:3]))
    print(f"{len(filas)} decisiones, {len(config.NOMBRES)} brazos")
    print(f"{'brazo':<14}{'ingenuo':>10}{'ips':>10}{'real':>10}")
    for brazo, nombre in enumerate(config.NOMBRES):
        print(f"{nombre:<14}{ingenuo(filas, brazo):>10.4f}"
              f"{ips(filas, brazo):>10.4f}{verdad(brazo):>10.4f}")
