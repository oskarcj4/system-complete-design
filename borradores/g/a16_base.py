"""Ayudas de la guía A16. Las figuras salen de borradores/lib.py y tools/seqdiag.py."""
import html, pathlib, sys

WT = pathlib.Path(__file__).resolve().parents[2]           # raíz de este árbol de trabajo
SRC = WT / 'borradores' / 'a16src'
sys.path.insert(0, str(WT / 'tools'))
import seqdiag  # noqa: E402  (antes de lib, para que lib reutilice el de este árbol)
sys.path.insert(0, str(WT / 'borradores'))
import lib  # noqa: E402

_n = [0]


def fig(svg_fn, caption):
    """svg_fn(fid) devuelve el SVG; la numeración y los ids salen del contador."""
    _n[0] += 1
    fid = f'fa16{_n[0]}'
    return lib.figure(svg_fn(fid), f'<b>Figura A16.{_n[0]}.</b> {caption}')


def caja(x, y, w, h, titulo, lineas=(), capa='service', cls=None):
    rect = (f'<rect class="{cls}" x="{x}" y="{y}" width="{w}" height="{h}" rx="8"/>' if cls else
            f'<rect class="dg-layer" style="--c: var(--l-{capa})" x="{x}" y="{y}" width="{w}" height="{h}" rx="8"/>')
    out = [rect, lib.text(x + w / 2, y + 22, titulo, 'dg-label', 'middle')]
    for i, ln in enumerate(lineas):
        out.append(lib.text(x + w / 2, y + 40 + 16 * i, ln, 'dg-tiny', 'middle'))
    return ''.join(out)


def flecha(fid, d, etiqueta=None, x=0, y=0, punteada=False):
    return lib.edge(fid, d, dashed=punteada, label=etiqueta, lx=x, ly=y)


def dibujo(alto, titulo, desc, partes):
    """partes(fid) devuelve una lista de fragmentos SVG."""
    return lambda fid: lib.svg(fid, 770, alto, titulo, desc, '\n'.join(partes(fid)))


def secuencia(titulo, desc, actores, mensajes):
    return lambda fid: seqdiag.seq(fid, titulo, desc, actores, mensajes)


def archivo(ruta, lang, resumen=None, fuente=None):
    """Un archivo completo del proyecto. Con resumen, va plegado."""
    texto = (SRC / (fuente or ruta)).read_text(encoding='utf-8').rstrip('\n')
    pre = f'<pre data-lang="{lang}" data-file="{ruta}"><code>{html.escape(texto, quote=False)}</code></pre>\n'
    if resumen:
        return (f'<details class="solution file-full" data-toc="skip">\n<summary>{resumen}</summary>\n'
                f'<div class="solution-body">\n{pre}</div>\n</details>\n')
    return pre


def java(clase, resumen=None, test=False):
    base = 'src/test/java/lab/recetas/' if test else 'src/main/java/lab/recetas/'
    return archivo(base + clase + '.java', 'java', resumen)


def codigo(lang, texto):
    return f'<pre data-lang="{lang}"><code>{html.escape(texto.strip(chr(10)), quote=False)}</code></pre>\n'


def porque(decision, descartas, mal):
    return ('<dl class="pj-why">\n'
            f'<div><dt>La decisión</dt><dd>{decision}</dd></div>\n'
            f'<div><dt>Lo que descartas</dt><dd>{descartas}</dd></div>\n'
            f'<div><dt>Qué puede salir mal</dt><dd>{mal}</dd></div>\n</dl>\n')


def aviso(tipo, etiqueta, texto):
    return f'<aside class="callout callout--{tipo}">\n<p class="callout-label">{etiqueta}</p>\n<p>{texto}</p>\n</aside>\n'


def tabla(cabezas, filas, clase='t'):
    th = ''.join(f'<th>{c}</th>' for c in cabezas)
    tr = ''.join('<tr>' + ''.join(f'<td>{c}</td>' for c in f) + '</tr>\n' for f in filas)
    return f'<div class="table-wrap">\n<table class="{clase}">\n<thead><tr>{th}</tr></thead>\n<tbody>\n{tr}</tbody>\n</table>\n</div>\n'


DOC = '<span class="badge badge--doc">Documentado</span>'
REF = '<span class="badge badge--ref">Diseño de referencia</span>'
