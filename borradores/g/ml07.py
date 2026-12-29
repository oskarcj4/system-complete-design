import math
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import lib  # noqa: E402
from lib import *  # noqa: E402,F403

WT = HERE.parent.parent
lib.ROOT = WT                                   # build() usa el tools/ de este árbol
lib.SCR = Path(os.environ.get('ML07_TMP', tempfile.gettempdir()))   # el fragmento no se versiona
SRC = WT / 'borradores' / 'ml07src'


def rd(p):
    return (SRC / p).read_text(encoding='utf-8')


P = []
add = P.append
ML0 = 'ml00-laboratorio.html'
ML1 = 'ml01-linea-base.html'
ML2 = 'ml02-comprados-juntos.html'
ML3 = 'ml03-para-ti.html'
ML4 = 'ml04-dos-torres.html'
M43 = '../modules/m43-datos-recomendacion.html'
M47 = '../modules/m47-reranking-exploracion.html'
REF = '<span class="badge badge--ref">Diseño de referencia</span>'
DOC = '<span class="badge badge--doc">Documentado</span>'


def fig(n, fid, title, desc, h, body, caption, w=770):
    """Figura numerada a partir de una lista de piezas SVG."""
    add(figure(svg(fid, w, h, title, desc, '\n'.join(body)), f'<b>Figura ML07.{n}.</b> {caption}'))


def rect(x, y, w, h, cls='dg-box', layer=None, rx=8):
    if layer:
        return f'<rect class="dg-layer" style="--c: var(--l-{layer})" x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{rx}"/>'
    return f'<rect class="{cls}" x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{rx}"/>'


def t(x, y, s, cls='dg-tiny', anchor='start'):
    return text(f'{x:g}', f'{y:g}', s, cls, anchor)


def poly(pts, color, dash=False):
    d = ' '.join(f'{x:.1f},{y:.1f}' for x, y in pts)
    da = ' stroke-dasharray="6 4"' if dash else ''
    return f'<polyline points="{d}" fill="none" style="stroke: var(--l-{color})" stroke-width="2"{da}/>'


for parte in ('ml07_1.py', 'ml07_2.py', 'ml07_3.py'):
    exec((HERE / parte).read_text(encoding='utf-8'))

body = ''.join(P)
check_ids(body)
sys.exit(build({"id": "ml07", "num": "ML07", "file": "ml07-bandits.html", "title": "Explorar con bandits",
                "desc": "Un simulador de clics con CTR oculto en Python y numpy: azar y codicioso como líneas base, epsilon-greedy, UCB1, Thompson y un bandit contextual lineal, arrepentimiento con varias semillas, propensión registrada, recompensa tardía y el bucle de retroalimentación con y sin exploración.",
                "lead": "Un catálogo recibe cien videos nuevos y pocas impresiones para probarlos. Si muestras siempre el que va ganando, nunca te enteras de que otro era mejor; si pruebas todo por igual, pierdes clics. Aquí construyes un mundo simulado donde sabes la respuesta, pones seis formas de decidir a competir en él y mides cuánto pierde cada una.",
                "block": "ML System Design", "time": "5 a 6 h", "mods": "M47", "exercises": True}, body, 'ml07'))
