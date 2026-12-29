"""Candidatos con Cypher y con Graph Data Science."""
from personas import config

ORDENES = {"comunes": "comunes", "jaccard": "jaccard", "adamic_adar": "aa"}

AMIGOS_DE_AMIGOS = """
MATCH (a:Persona {id: $id})-[:AMIGO]-(c:Persona)
CALL (a, c) {
  MATCH (c)-[:AMIGO]-(x:Persona)
  WHERE x <> a
  RETURN x
  LIMIT $tope
}
WITH a, c, x
WHERE NOT EXISTS { (a)-[:AMIGO]-(x) }
WITH a, x, count(c) AS comunes,
     sum(1.0 / log(COUNT { (c)-[:AMIGO]-() })) AS aa
RETURN x.id AS id, comunes, aa,
       comunes * 1.0 / (COUNT { (a)-[:AMIGO]-() }
                        + COUNT { (x)-[:AMIGO]-() } - comunes) AS jaccard
ORDER BY %s DESC, id
LIMIT $k
"""

CAMINOS = """
MATCH (a:Persona {id: $id})-[:AMIGO]-(c:Persona)
RETURN count(c) AS amigos, sum(COUNT { (c)-[:AMIGO]-() }) AS caminos
"""


def candidatos(sesion, persona: int, metodo: str, k: int = config.K,
               tope: int = config.TOPE) -> list[int]:
    consulta = AMIGOS_DE_AMIGOS % ORDENES[metodo]
    filas = sesion.run(consulta, id=persona, k=k, tope=tope)
    return [f["id"] for f in filas]


def caminos(sesion, persona: int) -> tuple[int, int]:
    """Cuántos amigos tiene y cuántas aristas lee el segundo salto sin tope."""
    f = sesion.run(CAMINOS, id=persona).single()
    return f["amigos"], f["caminos"]


def amigos_de(sesion, persona: int) -> set[int]:
    filas = sesion.run("MATCH (:Persona {id: $id})-[:AMIGO]-(x) RETURN x.id AS id",
                       id=persona)
    return {f["id"] for f in filas}


def populares(sesion, red: str, persona: int, k: int = config.K) -> list[int]:
    """La línea base: las cuentas con más amistades que todavía no son amigas."""
    consulta = (
        f"MATCH (x:Persona:{config.ETIQUETAS[red]}) "
        "WITH x, COUNT { (x)-[:AMIGO]-() } AS grado "
        "ORDER BY grado DESC, x.id LIMIT 500 RETURN x.id AS id"
    )
    ya = amigos_de(sesion, persona) | {persona}
    return [f["id"] for f in sesion.run(consulta) if f["id"] not in ya][:k]


def proyectar(sesion, red: str, con_ocultas: bool = False) -> str:
    """Copia el grafo a la memoria de GDS. con_ocultas=True es la fuga de la falla 2."""
    nombre = f"{red}-fuga" if con_ocultas else red
    if sesion.run("CALL gds.graph.exists($n) YIELD exists", n=nombre).single()["exists"]:
        return nombre
    relaciones = {"AMIGO": {"orientation": "UNDIRECTED"}}
    if con_ocultas:
        relaciones["OCULTA"] = {"orientation": "UNDIRECTED"}
    sesion.run("CALL gds.graph.project($n, $etiqueta, $rel)", n=nombre,
               etiqueta=config.ETIQUETAS[red], rel=relaciones).consume()
    return nombre


def soltar(sesion, nombre: str) -> None:
    sesion.run("CALL gds.graph.drop($n, false) YIELD graphName", n=nombre).consume()


PPR = """
MATCH (a:Persona {id: $id})
CALL gds.pageRank.stream($grafo, {
  sourceNodes: [a], dampingFactor: $amortiguacion, maxIterations: $iteraciones
}) YIELD nodeId, score
WITH a, gds.util.asNode(nodeId) AS x, score
WHERE x <> a AND score > 0 AND NOT EXISTS { (a)-[:AMIGO]-(x) }
RETURN x.id AS id
ORDER BY score DESC, id
LIMIT $k
"""

SIMILITUD = """
MATCH (a:Persona {id: $id})
CALL gds.nodeSimilarity.filtered.stream($grafo, {
  sourceNodeFilter: a, topK: 200, similarityMetric: 'JACCARD'
}) YIELD node2, similarity
WITH a, gds.util.asNode(node2) AS x, similarity
WHERE NOT EXISTS { (a)-[:AMIGO]-(x) }
RETURN x.id AS id
ORDER BY similarity DESC, id
LIMIT $k
"""


def ppr(sesion, grafo: str, persona: int, k: int = config.K) -> list[int]:
    filas = sesion.run(PPR, id=persona, grafo=grafo, k=k,
                       amortiguacion=config.AMORTIGUACION,
                       iteraciones=config.ITERACIONES)
    return [f["id"] for f in filas]


def node_similarity(sesion, grafo: str, persona: int, k: int = config.K) -> list[int]:
    filas = sesion.run(SIMILITUD, id=persona, grafo=grafo, k=k)
    return [f["id"] for f in filas]
