"""Provoca carga y resume qué respondió la API. Uso: uv run python fallas.py medir | viral | canary."""
import asyncio
import sys
import time
import uuid
from collections import Counter

import httpx
import numpy as np

from feed import config


async def pedir(c: httpx.AsyncClient, user_id: int) -> dict:
    t0 = time.perf_counter()
    r = await c.get("/v1/feed", params={"user_id": user_id})
    r.raise_for_status()
    return r.json() | {"cliente_ms": 1000 * (time.perf_counter() - t0)}


async def ronda(c: httpx.AsyncClient, n: int, a_la_vez: int = 8) -> list[dict]:
    paso = asyncio.Semaphore(a_la_vez)

    async def una(i: int) -> dict:
        async with paso:
            return await pedir(c, 1 + (i * 37) % 610)

    return await asyncio.gather(*(una(i) for i in range(n)))


def resumen(titulo: str, rs: list[dict]) -> None:
    ms = [r["total_ms"] for r in rs]
    print(f"== {titulo}: {len(rs)} respuestas")
    print("  fuente    ", dict(Counter(r["fuente"] for r in rs)))
    print("  versión   ", dict(Counter(r["version"] for r in rs)))
    print("  degradadas", dict(Counter(f"{d['etapa']}:{d['motivo']}" for r in rs for d in r["degradadas"])))
    print(f"  total_ms   p50 {np.percentile(ms, 50):.1f}  p99 {np.percentile(ms, 99):.1f}")
    for v in sorted({r["version"] for r in rs}):
        ranker_ms = [r["ms"]["ranker"] for r in rs if r["version"] == v and "ranker" in r["ms"]]
        if ranker_ms:
            print(f"  ranker {v}  p99 {np.percentile(ranker_ms, 99):.1f} ms")


async def main(que: str) -> None:
    async with httpx.AsyncClient(base_url=config.API, timeout=5) as c:
        if que == "viral":
            resumen("antes", await ronda(c, 300))
            for i in range(200):   # 200 personas distintas dicen que les gustó la misma película
                ev = {"user_id": 1 + i, "movie_id": 318, "rating": 5.0, "event_id": str(uuid.uuid4())}
                (await c.post("/v1/eventos", json=ev)).raise_for_status()
            resumen("durante", await ronda(c, 1000, a_la_vez=64))
            print((await c.get("/salud")).json()["contadores"])
        else:
            resumen(que, await ronda(c, 610 if que == "canary" else 300))


if __name__ == "__main__":
    que = sys.argv[1] if len(sys.argv) > 1 else "medir"
    if que not in ("medir", "viral", "canary"):
        sys.exit("uso: uv run python fallas.py medir | viral | canary")
    asyncio.run(main(que))
