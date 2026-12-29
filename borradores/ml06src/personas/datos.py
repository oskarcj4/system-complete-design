"""Descarga ego-Facebook, genera el grafo sintético y esconde aristas."""
import gzip
import hashlib
import random
import urllib.request

from personas import config

Arista = tuple[int, int]


def descargar() -> None:
    config.SNAP.mkdir(parents=True, exist_ok=True)
    destino = config.SNAP / "facebook_combined.txt.gz"
    if not destino.exists():
        urllib.request.urlretrieve(config.URL_SNAP, destino)
    suma = hashlib.sha256(destino.read_bytes()).hexdigest()
    if suma != config.SHA256_SNAP:
        raise SystemExit(f"SHA-256 distinto: {suma}. Borra {destino} y descarga de nuevo.")
    print(f"ego-Facebook en {destino}")


def par(a: int, b: int) -> Arista:
    """La amistad no tiene dirección: el par se guarda con el menor primero."""
    return (a, b) if a < b else (b, a)


def leer_snap(ruta) -> list[Arista]:
    with gzip.open(ruta, "rt") as f:
        aristas = {par(*map(int, linea.split())) for linea in f}
    return sorted((a, b) for a, b in aristas if a != b)


def mundo_pequeno(n: int, k: int, beta: float, azar: random.Random) -> set[Arista]:
    """Watts-Strogatz: anillo con k vecinos por nodo, y beta de las aristas reconectadas."""
    aristas = {par(i, (i + j) % n) for i in range(n) for j in range(1, k // 2 + 1)}
    for a, b in sorted(aristas):
        if azar.random() < beta:
            c = azar.randrange(n)
            nueva = par(a, c)
            if c != a and nueva not in aristas:
                aristas.remove((a, b))
                aristas.add(nueva)
    return aristas


def con_famosos(aristas: set[Arista], n: int, famosos: int, seguidores: int,
                azar: random.Random) -> set[Arista]:
    """Suma nodos n, n+1… conectados a muchísima gente: los de grado enorme."""
    todas = set(aristas)
    for famoso in range(n, n + famosos):
        for persona in azar.sample(range(n), seguidores):
            todas.add((persona, famoso))
    return todas


def ocultar(aristas: list[Arista], fraccion: float,
            azar: random.Random) -> tuple[list[Arista], list[Arista]]:
    """Esconde una fracción sin dejar a nadie sin ninguna arista visible."""
    grado: dict[int, int] = {}
    for a, b in aristas:
        grado[a] = grado.get(a, 0) + 1
        grado[b] = grado.get(b, 0) + 1
    mezcla = sorted(aristas)
    azar.shuffle(mezcla)
    meta = round(len(mezcla) * fraccion)
    ocultas = []
    for a, b in mezcla:
        if len(ocultas) == meta:
            break
        if grado[a] > 1 and grado[b] > 1:
            ocultas.append((a, b))
            grado[a] -= 1
            grado[b] -= 1
    visibles = sorted(set(aristas) - set(ocultas))
    return visibles, sorted(ocultas)


def escribir(ruta, aristas) -> None:
    ruta.write_text("".join(f"{a}\t{b}\n" for a, b in aristas), encoding="utf-8")


def leer(red: str, cuales: str) -> list[Arista]:
    ruta = config.GRAFO / f"{red}-{cuales}.tsv"
    if not ruta.exists():
        raise SystemExit(f"falta {ruta}: corre uv run pymk preparar")
    with ruta.open(encoding="utf-8") as f:
        return [tuple(map(int, linea.split("\t"))) for linea in f]


def preparar() -> None:
    config.GRAFO.mkdir(parents=True, exist_ok=True)
    azar = random.Random(config.SEMILLA)
    real = leer_snap(config.SNAP / "facebook_combined.txt.gz")
    s = config.SINTETICO
    base = mundo_pequeno(s["nodos"], s["vecinos"], s["reconexion"], azar)
    sintetico = con_famosos(base, s["nodos"], s["famosos"], s["seguidores"], azar)
    desplazado = sorted((a + config.BASE_SINTETICA, b + config.BASE_SINTETICA)
                        for a, b in sintetico)
    for red, aristas in (("facebook", real), ("sintetico", desplazado)):
        visibles, ocultas = ocultar(aristas, config.OCULTAS, azar)
        escribir(config.GRAFO / f"{red}-visibles.tsv", visibles)
        escribir(config.GRAFO / f"{red}-ocultas.tsv", ocultas)
        print(f"{red}: {len(visibles)} visibles, {len(ocultas)} ocultas")
