"""Llena Redis desde cero con el estado que dejan los dos primeros tramos y guarda la lista de respaldo."""
import json

import pandas as pd
import redis

from feed import config, entrenar, offline


def cargar(r: redis.Redis, historia: pd.DataFrame, peliculas: dict) -> None:
    mem = entrenar.Memoria(peliculas)
    for e in historia.itertuples():
        mem.aplicar(e.user_id, e.movie_id, e.rating)
    r.flushdb()
    p = r.pipeline(transaction=False)
    for uid, u in mem.usuarios.items():
        p.hset(f"u:{uid}", mapping={"n": u.n, "suma": u.suma, "recientes": json.dumps(u.recientes),
                                    "generos": json.dumps(u.generos)})
        p.sadd(f"u:{uid}:vistos", *u.vistos)
    for mid, i in mem.items.items():
        p.hset(f"i:{mid}", mapping={"n": i.n, "suma": i.suma, "positivos": i.positivos})
        p.zadd("popular", {mid: i.positivos})
    for mid, lista in offline.cargar_vecinos().items():
        p.set(f"vec:{mid}", json.dumps(lista))
    p.execute()
    respaldo = mem.populares(200)
    (config.ARTEFACTOS / "popular.json").write_text(json.dumps(respaldo), encoding="utf-8")
    print(f"{len(mem.usuarios)} personas y {len(mem.items)} películas en Redis")


def respaldo() -> list[tuple[int, float]]:
    crudo = json.loads((config.ARTEFACTOS / "popular.json").read_text(encoding="utf-8"))
    return [(int(m), float(s)) for m, s in crudo]
