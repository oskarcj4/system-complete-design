import asyncio
import threading

from feed import config, etapas


def test_el_presupuesto_suma_el_total():
    assert sum(config.PRESUPUESTO_MS.values()) == config.TOTAL_MS == 200


def test_una_etapa_lenta_se_abandona():
    async def prueba():
        p = etapas.Plazo()
        assert await p.etapa("filtros", lambda: asyncio.sleep(1, "tarde")) is None
        return p.degradadas
    assert asyncio.run(prueba()) == [{"etapa": "filtros", "motivo": "timeout"}]


def test_sin_tiempo_no_se_intenta():
    async def prueba():
        p = etapas.Plazo(total_ms=config.PRESUPUESTO_MS["margen"])
        await p.etapa("ranker", lambda: asyncio.sleep(0, 1))
        return p.degradadas[0]["motivo"]
    assert asyncio.run(prueba()) == "sin_tiempo"


def test_el_corte_abre_y_vuelve():
    t = [0.0]
    c = etapas.Corte(umbral=3, segundos=5, reloj=lambda: t[0])
    for _ in range(3):
        c.resultado(False)
    assert c.abierto()
    t[0] = 6.0
    assert not c.abierto()
    c.resultado(True)
    assert c.fallos == 0


def test_el_cupo_se_libera_cuando_el_hilo_termina():
    async def prueba():
        cupo, soltar = etapas.Cupo(1), threading.Event()
        p = etapas.Plazo()
        await p.etapa("ranker", lambda: cupo.correr(soltar.wait, 5))   # se abandona por timeout
        await p.etapa("ranker", lambda: cupo.correr(soltar.wait, 5))   # el hilo sigue ocupado
        soltar.set()
        await asyncio.sleep(0.05)
        return [d["motivo"] for d in p.degradadas], cupo.libres
    assert asyncio.run(prueba()) == (["timeout", "sin_cupo"], 1)
