"""El feature store online: qué claves hay en Redis, cómo se leen y cómo las cambia un evento."""
import json

import redis
import redis.asyncio

from feed import features

UNA_SEMANA = 7 * 24 * 3600


def usuario_de(h: dict, vistos: set) -> features.Usuario:
    return features.Usuario(n=int(h.get("n", 0)), suma=float(h.get("suma", 0)),
                            recientes=json.loads(h.get("recientes", "[]")), vistos={int(m) for m in vistos},
                            generos=json.loads(h.get("generos", "{}")))


def item_de(h: dict) -> features.Item:
    return features.Item(n=int(h.get("n", 0)), suma=float(h.get("suma", 0)), positivos=int(h.get("positivos", 0)))


def aplicar_evento(r: redis.Redis, ev: dict, generos: list[str]) -> bool:
    """Aplica un evento una sola vez. Devuelve False si ya estaba aplicado.

    La marca del evento y sus efectos van en la misma transacción: o entran los dos o ninguno.
    """
    marca, clave_u = f"evt:{ev['event_id']}", f"u:{ev['user_id']}"
    movie_id, rating = int(ev["movie_id"]), float(ev["rating"])
    while True:
        with r.pipeline() as p:
            try:
                p.watch(marca, clave_u)
                if p.exists(marca):
                    return False
                u = usuario_de(p.hgetall(clave_u), set())
                delta = features.Item()   # lo que este evento le suma a la película
                features.aplicar(u, delta, movie_id, rating, generos)
                p.multi()
                p.set(marca, 1, ex=UNA_SEMANA)
                p.hset(clave_u, mapping={"n": u.n, "suma": u.suma, "recientes": json.dumps(u.recientes),
                                         "generos": json.dumps(u.generos)})
                p.sadd(f"{clave_u}:vistos", movie_id)
                p.hincrby(f"i:{movie_id}", "n", delta.n)
                p.hincrbyfloat(f"i:{movie_id}", "suma", delta.suma)
                p.hincrby(f"i:{movie_id}", "positivos", delta.positivos)
                p.zincrby("popular", delta.positivos, movie_id)
                p.execute()
                return True
            except redis.WatchError:
                continue


class Tienda:
    """Las lecturas de la API, asíncronas."""

    def __init__(self, r: redis.asyncio.Redis):
        self.r = r

    async def usuario(self, user_id: int) -> features.Usuario:
        async with self.r.pipeline(transaction=False) as p:
            p.hgetall(f"u:{user_id}")
            p.smembers(f"u:{user_id}:vistos")
            h, vistos = await p.execute()
        return usuario_de(h, vistos)

    async def populares(self, n: int) -> list[tuple[int, float]]:
        return [(int(m), float(s)) for m, s in await self.r.zrevrange("popular", 0, n - 1, withscores=True)]

    async def vecinos(self, ids: list[int]) -> dict[int, list]:
        if not ids:
            return {}
        crudos = await self.r.mget([f"vec:{m}" for m in ids])
        return {m: json.loads(c) for m, c in zip(ids, crudos) if c}

    async def retiradas(self) -> set[int]:
        return {int(m) for m in await self.r.smembers("retiradas")}

    async def items(self, ids: list[int]) -> dict[int, features.Item]:
        if not ids:
            return {}
        async with self.r.pipeline(transaction=False) as p:
            for m in ids:
                p.hgetall(f"i:{m}")
            hs = await p.execute()
        return {m: item_de(h) for m, h in zip(ids, hs)}
