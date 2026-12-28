"""Las reglas de privacidad: se aplican al final y no las decide ningún puntaje."""
from dataclasses import dataclass, field


@dataclass
class Reglas:
    """Lo que sabe el servicio sobre una persona en el momento de sugerirle."""
    bloqueados: set[int] = field(default_factory=set)   # en las dos direcciones
    rechazados: set[int] = field(default_factory=set)   # en las dos direcciones
    privados: set[int] = field(default_factory=set)     # ocultan su lista de amigos


def permitido(persona: int, candidato: int, reglas: Reglas) -> bool:
    return (candidato != persona
            and candidato not in reglas.bloqueados
            and candidato not in reglas.rechazados)


def filtrar(persona: int, candidatos: list[int], reglas: Reglas) -> list[int]:
    return [c for c in candidatos if permitido(persona, c, reglas)]


def explicar(en_comun: set[int], reglas: Reglas) -> list[int]:
    """Los amigos en común que se pueden nombrar: ni privados ni bloqueados."""
    visibles = en_comun - reglas.privados - reglas.bloqueados
    return sorted(visibles)


class MemoriaReglas:
    """El almacén de reglas en memoria, para las pruebas y para entender el contrato."""

    def __init__(self):
        self._bloqueos: dict[int, set[int]] = {}
        self._rechazos: dict[int, set[int]] = {}
        self._privados: set[int] = set()
        self._mostrados: dict[int, set[int]] = {}

    def bloquear(self, a: int, b: int) -> None:
        self._bloqueos.setdefault(a, set()).add(b)
        self._bloqueos.setdefault(b, set()).add(a)

    def rechazar(self, a: int, b: int) -> None:
        self._rechazos.setdefault(a, set()).add(b)
        self._rechazos.setdefault(b, set()).add(a)

    def ocultar_lista(self, a: int) -> None:
        self._privados.add(a)

    def leer(self, persona: int) -> Reglas:
        return Reglas(set(self._bloqueos.get(persona, ())),
                      set(self._rechazos.get(persona, ())),
                      set(self._privados))

    def reservar(self, persona: int, ids: list[int], maximo: int) -> list[int]:
        """Deja pasar lo ya mostrado hoy y, de lo nuevo, solo lo que entra en el cupo."""
        ya = self._mostrados.setdefault(persona, set())
        salen = []
        for i in ids:
            if i in ya:
                salen.append(i)
            elif len(ya) < maximo:
                ya.add(i)
                salen.append(i)
        return salen


class RedisReglas:
    """El mismo contrato sobre Redis: conjuntos y una transacción por escritura."""

    def __init__(self, r, dia):   # dia es una función: el servicio vive más de un día
        self.r = r
        self.dia = dia

    def _par(self, prefijo: str, a: int, b: int) -> None:
        tubo = self.r.pipeline(transaction=True)
        tubo.sadd(f"{prefijo}:{a}", b)
        tubo.sadd(f"{prefijo}:{b}", a)
        tubo.execute()

    def bloquear(self, a: int, b: int) -> None:
        self._par("bloqueo", a, b)

    def rechazar(self, a: int, b: int) -> None:
        self._par("rechazo", a, b)

    def ocultar_lista(self, a: int) -> None:
        self.r.sadd("privados", a)

    def leer(self, persona: int) -> Reglas:
        tubo = self.r.pipeline(transaction=False)
        tubo.smembers(f"bloqueo:{persona}")
        tubo.smembers(f"rechazo:{persona}")
        tubo.smembers("privados")
        b, z, p = tubo.execute()
        return Reglas({int(x) for x in b}, {int(x) for x in z}, {int(x) for x in p})

    def reservar(self, persona: int, ids: list[int], maximo: int) -> list[int]:
        llave = f"mostrados:{persona}:{self.dia()}"
        ya = {int(x) for x in self.r.smembers(llave)}
        salen, nuevos = [], []
        for i in ids:
            if i in ya:
                salen.append(i)
            elif len(ya) + len(nuevos) < maximo:
                nuevos.append(i)
                salen.append(i)
        if nuevos:
            tubo = self.r.pipeline(transaction=True)
            tubo.sadd(llave, *nuevos)
            tubo.expire(llave, 2 * 24 * 3600)
            tubo.execute()
        return salen
