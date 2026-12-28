"""La misma pregunta en Neo4j y en Redis: cuánto tarda y si contestan lo mismo."""
import time

from personas import cargar, config, evaluar, grafo, listas


def percentil(valores: list[float], p: float) -> float:
    orden = sorted(valores)
    return orden[min(len(orden) - 1, int(p * len(orden)))]


def cronometrar(funcion) -> tuple[list[int], float]:
    inicio = time.perf_counter()
    resultado = funcion()
    return resultado, (time.perf_counter() - inicio) * 1000


def comparar(red: str, tope: int, n: int = 100) -> None:
    personas = evaluar.muestra(evaluar.ocultas_por_persona(red), n)
    r = listas.conectar()
    ms_neo, ms_redis, iguales = [], [], 0
    with cargar.conectar() as driver, driver.session() as s:
        for p in personas:
            a, t1 = cronometrar(lambda: grafo.candidatos(s, p, "adamic_adar", tope=tope))
            b, t2 = cronometrar(lambda: listas.candidatos(r, p, "adamic_adar", tope=tope))
            ms_neo.append(t1)
            ms_redis.append(t2)
            iguales += a == b
    nombre = "sin tope" if tope >= config.SIN_TOPE else f"tope {tope}"
    print(f"{red}, {nombre}, {len(personas)} personas")
    for etiqueta, ms in (("Neo4j", ms_neo), ("Redis", ms_redis)):
        print(f"  {etiqueta}: p50 {percentil(ms, 0.5):.1f} ms, p99 {percentil(ms, 0.99):.1f} ms")
    print(f"  listas idénticas: {iguales} de {len(personas)}")
