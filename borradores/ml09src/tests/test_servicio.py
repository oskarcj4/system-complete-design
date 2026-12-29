import asyncio

from feed import ranker


def pedir(armar, rk=None):
    async def prueba():
        return await armar(rk).feed(1, k=3)
    return asyncio.run(prueba())


def test_camino_completo(armar):
    r = pedir(armar)
    assert r["fuente"] == "ranker" and r["degradadas"] == []
    ids = [i["movie_id"] for i in r["items"]]
    assert sorted(ids) == [20, 30, 40]   # la 10 ya la vio


def test_ranker_lento_responde_con_lo_popular(armar, ranker_falso):
    ranker_falso.demora = 0.3
    r = pedir(armar, ranker_falso)
    assert r["fuente"] == "popular" and r["degradadas"] == [{"etapa": "ranker", "motivo": "timeout"}]
    assert r["items"][0]["movie_id"] == 40


def test_redis_caido_responde_con_la_lista_local(armar, server):
    server.connected = False
    r = pedir(armar)
    assert r["fuente"] == "popular_local" and r["items"][0]["movie_id"] == 40
    assert {d["etapa"] for d in r["degradadas"]} >= {"features", "candidatos.popular", "filtros"}


def test_retirada_no_sale(armar, redis_sync):
    redis_sync.sadd("retiradas", 40)
    r = pedir(armar)
    assert 40 not in [i["movie_id"] for i in r["items"]]


def test_canary_es_estable():
    usuarios = range(1, 1001)
    assert all(ranker.version_para(u, 0, True) == "v1" for u in usuarios)
    assert all(ranker.version_para(u, 100, False) == "v1" for u in usuarios)
    v2 = [u for u in usuarios if ranker.version_para(u, 10, True) == "v2"]
    assert v2 == [u for u in usuarios if ranker.version_para(u, 10, True) == "v2"]
    assert set(v2) <= {u for u in usuarios if ranker.version_para(u, 50, True) == "v2"}
