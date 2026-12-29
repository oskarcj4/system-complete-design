"""El presupuesto: un plazo por request, un límite por etapa, un corte para Redis y un cupo para el ranker."""
import asyncio
import time
from concurrent.futures import ThreadPoolExecutor

from opentelemetry import trace

from feed import config

tracer = trace.get_tracer("feed")


class SinCupo(Exception):
    """Todos los hilos del ranker están ocupados."""


class Abierto(Exception):
    """El corte está abierto: no se intenta."""


class Corte:
    """Circuit breaker mínimo: tras varios fallos seguidos, deja de intentar por unos segundos."""

    def __init__(self, umbral: int = config.FALLOS_PARA_ABRIR, segundos: float = config.ABIERTO_S, reloj=time.monotonic):
        self.umbral, self.segundos, self.reloj = umbral, segundos, reloj
        self.fallos, self.hasta = 0, 0.0

    def abierto(self) -> bool:
        return self.reloj() < self.hasta

    def resultado(self, ok: bool) -> None:
        self.fallos = 0 if ok else self.fallos + 1
        if self.fallos >= self.umbral:
            self.hasta = self.reloj() + self.segundos


class Cupo:
    """Hilos para el trabajo de CPU. El lugar se libera cuando el hilo termina, no cuando se deja de esperar."""

    def __init__(self, n: int = config.HILOS_RANKER):
        self.libres = n
        self.pool = ThreadPoolExecutor(max_workers=n, thread_name_prefix="ranker")

    def _soltar(self, _) -> None:
        self.libres += 1

    async def correr(self, funcion, *args):
        if self.libres <= 0:
            raise SinCupo()
        self.libres -= 1
        futuro = asyncio.get_running_loop().run_in_executor(self.pool, funcion, *args)
        futuro.add_done_callback(self._soltar)
        return await asyncio.shield(futuro)   # el timeout deja de esperar, no cancela el hilo


class Plazo:
    """El reloj de una request: cuánto queda y qué se degradó."""

    def __init__(self, total_ms: int = config.TOTAL_MS):
        self.inicio, self.total_ms = time.perf_counter(), total_ms
        self.degradadas: list[dict] = []
        self.ms: dict[str, float] = {}

    def gastado_ms(self) -> float:
        return 1000 * (time.perf_counter() - self.inicio)

    async def etapa(self, nombre: str, fabrica, limite_ms: float | None = None):
        """Corre la corrutina que devuelve fabrica(). Si no llega a tiempo o falla, devuelve None y lo anota."""
        base = nombre.split(".")[0]
        limite = config.PRESUPUESTO_MS[base] if limite_ms is None else limite_ms
        limite = min(limite, self.total_ms - config.PRESUPUESTO_MS["margen"] - self.gastado_ms())
        t0, motivo, valor = time.perf_counter(), None, None
        with tracer.start_as_current_span(nombre) as span:
            span.set_attribute("feed.limite_ms", max(0.0, limite))
            if limite <= 0:
                motivo = "sin_tiempo"
            else:
                try:
                    valor = await asyncio.wait_for(fabrica(), limite / 1000)
                except TimeoutError:
                    motivo = "timeout"
                except SinCupo:
                    motivo = "sin_cupo"
                except Abierto:
                    motivo = "corte"
                except Exception as error:
                    motivo = "error"
                    span.record_exception(error)
            if motivo:
                span.set_attribute("feed.degradada", motivo)
                self.degradadas.append({"etapa": nombre, "motivo": motivo})
        self.ms[nombre] = round(1000 * (time.perf_counter() - t0), 2)
        return valor
