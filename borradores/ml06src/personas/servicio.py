"""Candidatos, filtros, cupo y explicación, en ese orden."""
from datetime import date

from personas import cargar, config, grafo, listas, reglas


class Servicio:
    """fuente tiene candidatos(persona, metodo, n) y amigos(persona)."""

    def __init__(self, fuente, almacen):
        self.fuente = fuente
        self.almacen = almacen

    def sugerencias(self, persona: int, k: int, metodo: str) -> list[dict]:
        r = self.almacen.leer(persona)
        # Se piden de más porque los filtros van a tachar algunos.
        crudos = self.fuente.candidatos(persona, metodo, k * 5)
        permitidos = reglas.filtrar(persona, crudos, r)[:k]
        salen = self.almacen.reservar(persona, permitidos, config.CUPO_DIARIO)
        mios = self.fuente.amigos(persona)
        respuesta = []
        for c in salen:
            comun = mios & self.fuente.amigos(c)
            respuesta.append({"id": c, "en_comun": reglas.explicar(comun, r)})
        return respuesta

    def bloquear(self, a: int, b: int) -> None:
        self.almacen.bloquear(a, b)

    def rechazar(self, a: int, b: int) -> None:
        self.almacen.rechazar(a, b)


class FuenteNeo4j:
    def __init__(self, driver):
        self.driver = driver

    def candidatos(self, persona: int, metodo: str, n: int) -> list[int]:
        with self.driver.session() as s:
            if metodo == "ppr":
                red = "facebook" if persona < config.BASE_SINTETICA else "sintetico"
                return grafo.ppr(s, grafo.proyectar(s, red), persona, n)
            return grafo.candidatos(s, persona, metodo, n)

    def amigos(self, persona: int) -> set[int]:
        with self.driver.session() as s:
            return grafo.amigos_de(s, persona)


def real() -> Servicio:
    almacen = reglas.RedisReglas(listas.conectar(), lambda: date.today().isoformat())
    return Servicio(FuenteNeo4j(cargar.conectar()), almacen)
