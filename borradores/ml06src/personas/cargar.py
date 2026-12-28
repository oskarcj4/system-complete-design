"""Carga los dos grafos en Neo4j. Las aristas ocultas van con otro tipo."""
from neo4j import GraphDatabase

from personas import config, datos, grafo

LOTE = 5_000


def conectar():
    return GraphDatabase.driver(config.NEO4J_URI, auth=config.NEO4J_AUTH)


def lotes(filas, tam: int = LOTE):
    for i in range(0, len(filas), tam):
        yield filas[i:i + tam]


def vaciar(sesion) -> None:
    sesion.run("MATCH (n) CALL (n) { DETACH DELETE n } "
               "IN TRANSACTIONS OF 10000 ROWS").consume()


def cargar_red(sesion, red: str) -> None:
    etiqueta = config.ETIQUETAS[red]
    visibles = datos.leer(red, "visibles")
    ocultas = datos.leer(red, "ocultas")
    ids = sorted({x for par in visibles + ocultas for x in par})
    for lote in lotes(ids):
        sesion.run(f"UNWIND $ids AS id MERGE (p:Persona {{id: id}}) SET p:{etiqueta}",
                   ids=lote).consume()
    for tipo, aristas in (("AMIGO", visibles), ("OCULTA", ocultas)):
        for lote in lotes(aristas):
            sesion.run(
                "UNWIND $pares AS par "
                "MATCH (a:Persona {id: par[0]}), (b:Persona {id: par[1]}) "
                f"CREATE (a)-[:{tipo}]->(b)",
                pares=[list(p) for p in lote],
            ).consume()
    print(f"{red}: {len(ids)} personas, {len(visibles)} AMIGO, {len(ocultas)} OCULTA")


def cargar() -> None:
    with conectar() as driver, driver.session() as sesion:
        vaciar(sesion)
        sesion.run("CREATE CONSTRAINT persona_id IF NOT EXISTS "
                   "FOR (p:Persona) REQUIRE p.id IS UNIQUE").consume()
        for red in config.ETIQUETAS:
            grafo.soltar(sesion, red)          # una proyección vieja apunta a nodos borrados
            grafo.soltar(sesion, f"{red}-fuga")
            cargar_red(sesion, red)
