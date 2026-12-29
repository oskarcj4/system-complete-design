# Generador de proyectos/a20-inferencia-cpu.html. Uso: python -I borradores/g/a20.py (desde cualquier carpeta).
import pathlib, re, sys
AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent.parent
sys.path[:0] = [str(AQUI), str(AQUI.parent), str(RAIZ / 'tools')]
import seqdiag  # noqa: E402,F401  (la copia de este árbol, antes de que lib busque la suya)
import lib  # noqa: E402
lib.ROOT = RAIZ
from a20_1 import parte1  # noqa: E402
from a20_2 import parte2  # noqa: E402
from a20_3 import parte3  # noqa: E402

body = parte1() + parte2() + parte3()
# Las rutas largas en los resúmenes plegables pueden cortar después de cada barra (desbordaban a 390 px).
body = re.sub(r'<summary>.*?</summary>', lambda m: re.sub(r'(?<=\w)/', '/<wbr>', m.group(0)), body)
# "plugin" (de Maven) y "agente" (de OpenTelemetry) no son los términos del glosario de IA.
for viejo in ('su plugin', 'el agente de OpenTelemetry'):
    assert viejo in body, viejo
    body = body.replace(viejo, f'<span class="no-autolink">{viejo}</span>')
# Las figuras se numeran en el orden en que aparecen.
orden = iter(range(1, 100))
body = re.sub(r'Figura A20\.\d+\.', lambda m: f'Figura A20.{next(orden)}.', body)
lib.check_ids(body)
meta = {"id": "a20", "num": "A20", "file": "a20-inferencia-cpu.html", "title": "Banco de inferencia en una CPU",
        "desc": "Ollama y Spring AI en tu computadora: tiempo al primer token, tokens por segundo, prefill contra decode, cuantización, concurrencia y cold start, medidos por ti.",
        "lead": "¿Cuánto aguanta tu computadora? Construyes el banco que lo mide: un modelo chico en una CPU, una API que cronometra cada generación y los experimentos que separan leer el prompt de escribir la respuesta.",
        "block": "Bloque 5", "time": "4 a 6 h", "mods": "M12, M13, M14, M15", "exercises": True}
sys.exit(lib.build(meta, body, 'a20'))
