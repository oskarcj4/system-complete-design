"""Cuántas de las amistades escondidas recupera cada método."""
import csv
import random

from personas import cargar, config, datos, grafo, metricas

METODOS = ["popular", "comunes", "jaccard", "adamic_adar", "ppr", "similitud"]


def ocultas_por_persona(red: str) -> dict[int, set[int]]:
    total: dict[int, set[int]] = {}
    for a, b in datos.leer(red, "ocultas"):
        total.setdefault(a, set()).add(b)
        total.setdefault(b, set()).add(a)
    return total


def muestra(ocultas: dict[int, set[int]], n: int) -> list[int]:
    """Siempre las mismas personas: así las diferencias son pareadas."""
    azar = random.Random(config.SEMILLA)
    return azar.sample(sorted(ocultas), min(n, len(ocultas)))


def lista_de(sesion, metodo: str, red: str, grafo_gds: str, persona: int) -> list[int]:
    if metodo == "popular":
        return grafo.populares(sesion, red, persona)
    if metodo == "ppr":
        return grafo.ppr(sesion, grafo_gds, persona)
    if metodo == "similitud":
        return grafo.node_similarity(sesion, grafo_gds, persona)
    return grafo.candidatos(sesion, persona, metodo)


def medir(red: str, con_ocultas: bool = False, metodos=METODOS,
          n: int = config.MUESTRA) -> dict[str, list[float]]:
    ocultas = ocultas_por_persona(red)
    personas = muestra(ocultas, n)
    filas: dict[str, list[float]] = {}
    with cargar.conectar() as driver, driver.session() as s:
        nombre = grafo.proyectar(s, red, con_ocultas)
        for metodo in metodos:
            filas[metodo] = [metricas.recall(lista_de(s, metodo, red, nombre, p), ocultas[p])
                             for p in personas]
    return filas


def informe(red: str) -> None:
    filas = medir(red)
    base = filas["popular"]
    config.INFORME.mkdir(parents=True, exist_ok=True)
    ruta = config.INFORME / f"{red}-recall{config.K}.csv"
    with ruta.open("w", newline="", encoding="utf-8") as f:
        salida = csv.writer(f)
        salida.writerow(["metodo", "recall", "bajo", "alto", "dif", "dif_bajo", "dif_alto"])
        for metodo, valores in filas.items():
            bajo, alto = metricas.intervalo(valores)
            d, d_bajo, d_alto = metricas.diferencia(valores, base)
            salida.writerow([metodo, metricas.media(valores), bajo, alto, d, d_bajo, d_alto])
            print(f"{metodo:12} recall@{config.K} {metricas.media(valores):.4f} "
                  f"[{bajo:.4f}, {alto:.4f}]  contra popular {d:+.4f} "
                  f"[{d_bajo:+.4f}, {d_alto:+.4f}]")
    print(f"guardado en {ruta}")
