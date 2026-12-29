"""La request del feed: features, candidatos de tres fuentes, filtros, ranker y re-ranking."""
import asyncio
import time
from collections import Counter

from feed import candidatos, config, etapas, features, ranker, reranking
from feed.etapas import tracer


class Servicio:
    def __init__(self, tienda, vect, rk, peliculas: dict, respaldo: list, canary_pct: int = config.CANARY_PCT,
                 cache_s: float = config.CACHE_LOCAL_S):
        self.tienda, self.vect, self.rk, self.peliculas = tienda, vect, rk, peliculas
        self.respaldo, self.canary_pct, self.cache_s = respaldo, canary_pct, cache_s
        self.corte, self.cupo = etapas.Corte(), etapas.Cupo()
        self.retiradas: set[int] = set()   # la última lista conocida
        self._popular: tuple[float, list] = (0.0, [])
        self._items: dict[int, tuple[float, features.Item]] = {}
        self.contadores: Counter = Counter()

    async def redis(self, metodo: str, *args):
        """Toda lectura de Redis pasa por aquí, para que el corte la vea."""
        if self.corte.abierto():
            raise etapas.Abierto()
        ok = False
        try:
            valor = await getattr(self.tienda, metodo)(*args)
            ok = True
            return valor
        finally:
            self.corte.resultado(ok)   # un timeout cancela la corrutina y también cuenta

    async def populares(self) -> list:
        """La clave que todas las requests leen: se guarda en el proceso por un momento."""
        cuando, valor = self._popular
        if valor and time.monotonic() - cuando < self.cache_s:
            self.contadores["cache_popular"] += 1
            return valor
        valor = await self.redis("populares", config.POR_FUENTE)
        self._popular = (time.monotonic(), valor)
        return valor

    async def items(self, ids: list[int]) -> dict:
        ahora = time.monotonic()
        tengo = {m: self._items[m][1] for m in ids
                 if m in self._items and ahora - self._items[m][0] < self.cache_s}
        faltan = [m for m in ids if m not in tengo]
        if faltan:
            nuevos = await self.redis("items", faltan)
            self._items.update({m: (ahora, it) for m, it in nuevos.items()})
            tengo.update(nuevos)
        return tengo

    async def fuentes(self, plazo: etapas.Plazo, u: features.Usuario) -> dict:
        """Las tres a la vez. Si una no llega, las otras dos siguen."""
        async def popular():
            return candidatos.por_popular(await self.populares())

        async def item_item():
            if not u.recientes:   # sin historia no se llama a Redis: no es un éxito que el corte deba contar
                return {}
            return candidatos.por_item(u.recientes, await self.redis("vecinos", u.recientes))

        async def vectorial():
            return self.vect.buscar(u.recientes)

        nombres = {"popular": popular, "item_item": item_item, "vectorial": vectorial}
        listas = await asyncio.gather(*(plazo.etapa(f"candidatos.{n}", f) for n, f in nombres.items()))
        return candidatos.mezclar({n: l for n, l in zip(nombres, listas) if l})

    async def ordenar(self, u: features.Usuario, cands: dict, version: str) -> list[tuple[int, float]]:
        orden = sorted(cands)
        items = await self.items(orden)
        filas = [features.fila(u, items.get(m, features.Item()),
                               self.peliculas.get(m, {}).get("generos", []), cands[m]) for m in orden]
        puntajes = await self.cupo.correr(self.rk.puntuar, filas, version)
        return sorted(zip(orden, puntajes), key=lambda t: (-t[1], t[0]))

    async def feed(self, user_id: int, k: int = 10) -> dict:
        plazo = etapas.Plazo()
        with tracer.start_as_current_span("feed") as span:
            version = ranker.version_para(user_id, self.canary_pct, "v2" in self.rk.modelos)
            u = await plazo.etapa("features", lambda: self.redis("usuario", user_id)) or features.Usuario()
            cands = await self.fuentes(plazo, u)
            nuevas = await plazo.etapa("filtros", lambda: self.redis("retiradas"))
            if nuevas is not None:
                self.retiradas = nuevas
            cands = candidatos.quitar(cands, u.vistos, self.retiradas)
            ordenados = await plazo.etapa("ranker", lambda: self.ordenar(u, cands, version)) if cands else None
            fuente = "ranker"
            if ordenados is None:   # sin ranker: el orden de lo popular entre los candidatos
                fuente = "popular"
                ordenados = sorted(((m, p.get("popular", 0.0)) for m, p in cands.items()), key=lambda t: (-t[1], t[0]))
            if not ordenados:       # sin candidatos: la lista guardada al arrancar
                fuente = "popular_local"
                ordenados = [(m, s) for m, s in self.respaldo if m not in u.vistos and m not in self.retiradas]

            async def diversificar():
                generos = {m: self.peliculas.get(m, {}).get("generos", []) for m, _ in ordenados[: 3 * k]}
                return reranking.mmr(ordenados[: 3 * k], generos, k)

            ids = await plazo.etapa("reranking", diversificar) or [m for m, _ in ordenados[:k]]
            span.set_attribute("feed.fuente", fuente)
            span.set_attribute("feed.version", version)
        puntajes = dict(ordenados)
        self.contadores.update(["requests", f"fuente:{fuente}", f"version:{version}"])
        self.contadores.update(f"degradada:{d['etapa']}:{d['motivo']}" for d in plazo.degradadas)
        items = [{"movie_id": m, "titulo": self.peliculas.get(m, {}).get("titulo", ""),
                  "fuentes": sorted(cands.get(m, {})), "puntaje": round(puntajes[m], 4)} for m in ids]
        return {"user_id": user_id, "fuente": fuente, "version": version, "degradadas": plazo.degradadas,
                "ms": plazo.ms, "total_ms": round(plazo.gastado_ms(), 2), "items": items}
