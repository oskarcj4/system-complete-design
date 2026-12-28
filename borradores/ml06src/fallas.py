"""Cuatro fallas a propósito: hub, fuga, bloqueo y viejo."""
import sys
from datetime import date

from personas import (cargar, comparar, config, evaluar, grafo, listas, metricas,
                      reglas, servicio)


def hub():
    """Un amigo con miles de amistades: el segundo salto se dispara."""
    famoso = config.BASE_SINTETICA + config.SINTETICO["nodos"]
    with cargar.conectar() as driver, driver.session() as s:
        persona = min(grafo.amigos_de(s, famoso))
        amigos, leidas = grafo.caminos(s, persona)
        print(f"persona {persona}: {amigos} amigos, {leidas} aristas en el segundo salto")
        listas_ = {}
        for tope in (config.SIN_TOPE, config.TOPE):
            listas_[tope], ms = comparar.cronometrar(
                lambda: grafo.candidatos(s, persona, "adamic_adar", tope=tope))
            nombre = "sin tope" if tope == config.SIN_TOPE else f"tope {tope}"
            print(f"  {nombre}: {ms:.1f} ms")
    comunes = set(listas_[config.SIN_TOPE]) & set(listas_[config.TOPE])
    print(f"  sugerencias que coinciden: {len(comunes)} de {config.K}")


def fuga():
    """La proyección de GDS incluye las aristas que la evaluación escondió."""
    for con_ocultas in (False, True):
        filas = evaluar.medir("facebook", con_ocultas, metodos=["ppr"], n=50)
        nombre = "con fuga" if con_ocultas else "limpia"
        print(f"{nombre}: recall@{config.K} de PPR {metricas.media(filas['ppr']):.4f}")
    with cargar.conectar() as driver, driver.session() as s:
        grafo.soltar(s, "facebook-fuga")


def bloqueo():
    """Un bloqueo guardado en una sola dirección deja ver a quien bloqueó."""
    r = listas.conectar()
    with cargar.conectar() as driver:
        s = servicio.Servicio(servicio.FuenteNeo4j(driver),
                              reglas.RedisReglas(r, lambda: f"falla-{date.today()}"))
        ana = 0
        luis = s.sugerencias(ana, 1, "adamic_adar")[0]["id"]
        for llave in (f"bloqueo:{ana}", f"bloqueo:{luis}"):
            r.delete(llave)
        r.sadd(f"bloqueo:{ana}", luis)          # la versión rota: una sola dirección
        ve = [i["id"] for i in s.sugerencias(luis, 20, "adamic_adar")]
        print(f"{ana} bloqueó a {luis}, en una dirección. ¿{luis} ve a {ana}? {ana in ve}")
        s.bloquear(ana, luis)                   # la versión correcta
        ve = [i["id"] for i in s.sugerencias(luis, 20, "adamic_adar")]
        print(f"con las dos direcciones, ¿{luis} ve a {ana}? {ana in ve}")
        for llave in (f"bloqueo:{ana}", f"bloqueo:{luis}"):
            r.delete(llave)


def viejo():
    """Una amistad nueva llega a Neo4j y no a las listas de Redis."""
    r = listas.conectar()
    ana = 0
    with cargar.conectar() as driver, driver.session() as s:
        nuevo = grafo.candidatos(s, ana, "adamic_adar")[0]
        s.run("MATCH (a:Persona {id: $a}), (b:Persona {id: $b}) CREATE (a)-[:AMIGO]->(b)",
              a=ana, b=nuevo).consume()
        try:
            en_neo = nuevo in grafo.candidatos(s, ana, "adamic_adar")
            en_redis = nuevo in listas.candidatos(r, ana, "adamic_adar")
            print(f"{ana} se hizo amigo de {nuevo}. ¿Lo sigue sugiriendo Neo4j? {en_neo}")
            print(f"¿Y Redis, sin avisarle? {en_redis}")
        finally:
            s.run("MATCH (:Persona {id: $a})-[e:AMIGO]-(:Persona {id: $b}) DELETE e",
                  a=ana, b=nuevo).consume()


ESCENARIOS = {"hub": hub, "fuga": fuga, "bloqueo": bloqueo, "viejo": viejo}

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ESCENARIOS:
        raise SystemExit(f"uso: uv run python fallas.py {'|'.join(ESCENARIOS)}")
    ESCENARIOS[sys.argv[1]]()
