import pathlib
import sys

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
WT = HERE.parent.parent
sys.path.insert(0, str(WT / 'tools'))
sys.path.insert(0, str(WT / 'borradores'))
import seqdiag  # noqa: E402,F401  (la copia del worktree, antes de que lib busque otra)
import lib  # noqa: E402
from lib import *  # noqa: E402,F403

lib.ROOT = WT          # lib.build escribe en este worktree, no en el checkout principal
lib.SCR = HERE
lib.COMMENT['sql'] = '--'

SRC = WT / 'borradores' / 'a22src'


def rd(p):
    return (SRC / p).read_text(encoding='utf-8')


P = []
add = P.append
DOC = '<span class="badge badge--doc">Documentado</span>'
REF = '<span class="badge badge--ref">Diseño de referencia</span>'
M18 = '../modules/m18-cuotas-tokens.html'
M19 = '../modules/m19-router-flota.html'
M20 = '../modules/m20-producto-chatgpt.html'


def fg(n, svg_, cap, arch=False):
    add(figure(svg_, f'<b>Figura A22.{n}.</b> {cap}', arch))


def partir(w, tope=25):
    """Corta los bloques largos en líneas vacías, repartiendo las claves según sus marcas."""
    blocks, gaps = [], []
    for (src, keys, after), gap in zip(w.blocks, w.gaps):
        lines, keys = src.split('\n'), list(keys)
        while len(lines) > tope:
            cut = next((i for i in range(tope, 3, -1) if lines[i] == ''), None)
            if cut is None:
                cut = next(i for i in range(tope, 3, -1) if lines[i].strip() in ('', '}') or lines[i - 1].rstrip().endswith((';', '}', 'end')))
            head, lines = lines[:cut], lines[cut:]
            g = 0
            while lines and lines[0] == '':
                lines.pop(0)
                g += 1
            while head and head[-1] == '':
                head.pop()
                g += 1
            n = sum(1 for x in head if x.strip() == '@')
            blocks.append(('\n'.join(head), keys[:n], ''))
            gaps.append(g)
            keys = keys[n:]
        blocks.append(('\n'.join(lines), keys, after))
        gaps.append(gap)
    w.blocks, w.gaps = blocks, gaps
    return w


def walk(lang, path, src, que, quien, entra, sale, where, pseudo, plan):
    w = Walk(lang, path, que, quien, entra, sale, where, pseudo).from_file(src, plan)
    full = w.full()
    partir(w)
    assert w.full() == full, path
    # El resumen lleva solo el nombre: una ruta larga no se parte y desborda a 390 px.
    add(w.html().replace(f'<summary>Ver {path} completo', f'<summary>Ver {path.rsplit("/", 1)[-1]} completo'))


def entero(lang, path, src, que, quien, entra, sale, where):
    add(whole(lang, path, src, que, quien, entra, sale, where))


for parte in ('a22_1.py', 'a22_2.py', 'a22_3.py'):
    exec((HERE / parte).read_text(encoding='utf-8'))

body = ''.join(P)
check_ids(body)
code_ = build(
    {"id": "a22", "num": "A22", "file": "a22-cuotas.html", "title": "Cuotas, cola y router",
     "desc": "Diez personas y una CPU: cuotas por tokens que se reservan y se reconcilian en Redis con Lua, una generación a la vez con posición en la cola, 429 con Retry-After, un router entre dos modelos de Ollama y métricas en Prometheus, con Spring Boot y Spring Cloud Gateway.",
     "lead": "Tienes un modelo local y diez personas que quieren usarlo. La CPU genera una respuesta a la vez, y sin reglas la primera persona que pida un texto largo deja a las otras nueve esperando sin saber cuánto. Aquí construyes la puerta: cuánto puede gastar cada quien, quién va primero, qué modelo atiende y qué pasa cuando algo muere a mitad.",
     "block": "Bloque 5", "time": "5 a 7 h", "mods": "M18, M19, M20", "exercises": True}, body, 'a22')
sys.exit(code_)
