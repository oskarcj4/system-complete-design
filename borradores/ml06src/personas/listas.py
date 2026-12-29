"""La misma consulta sin base de grafos: una lista de amigos por persona en Redis."""
import redis

from personas import config, datos, medidas

LOTE = 5_000


def conectar() -> redis.Redis:
    return redis.Redis.from_url(config.REDIS_URL, decode_responses=True)


def clave(persona: int) -> str:
    return f"amigos:{persona}"


def cargar() -> None:
    r = conectar()
    for llaves in _paginas(r, "amigos:*"):
        r.delete(*llaves)
    for red in config.ETIQUETAS:
        aristas = datos.leer(red, "visibles")
        for i in range(0, len(aristas), LOTE):
            tubo = r.pipeline(transaction=False)
            for a, b in aristas[i:i + LOTE]:
                tubo.sadd(clave(a), b)
                tubo.sadd(clave(b), a)
            tubo.execute()
        print(f"{red}: {len(aristas)} aristas en Redis, en las dos direcciones")


def _paginas(r: redis.Redis, patron: str):
    lote = []
    for llave in r.scan_iter(match=patron, count=1000):
        lote.append(llave)
        if len(lote) == 1000:
            yield lote
            lote = []
    if lote:
        yield lote


def _conjuntos(valores) -> list[set[int]]:
    return [{int(x) for x in v} for v in valores]


def candidatos(r: redis.Redis, persona: int, metodo: str, k: int = config.K,
               tope: int = config.TOPE) -> list[int]:
    amigos = {int(x) for x in r.smembers(clave(persona))}
    orden = sorted(amigos)
    tubo = r.pipeline(transaction=False)
    for c in orden:
        tubo.scard(clave(c))
        tubo.srandmember(clave(c), tope)   # con tope mayor que la lista, la devuelve entera
    respuestas = tubo.execute()
    grados = dict(zip(orden, respuestas[0::2]))
    vecinos = dict(zip(orden, _conjuntos(respuestas[1::2])))
    total = medidas.puntuar(persona, amigos, vecinos, grados)
    if metodo == "comunes":
        puntos = {x: float(n) for x, (n, _) in total.items()}
    elif metodo == "adamic_adar":
        puntos = {x: aa for x, (_, aa) in total.items()}
    elif metodo == "jaccard":
        puntos = _jaccard(r, len(amigos), total)
    else:
        raise ValueError(f"método desconocido: {metodo}")
    return medidas.ordenar(puntos, k)


def _jaccard(r: redis.Redis, grado_a: int, total) -> dict[int, float]:
    ids = list(total)
    tubo = r.pipeline(transaction=False)
    for x in ids:
        tubo.scard(clave(x))
    grados = tubo.execute()
    return {x: medidas.jaccard(total[x][0], grado_a, g) for x, g in zip(ids, grados)}
