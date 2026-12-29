# Ayudas de la guía A18 sobre borradores/lib.py, apuntadas a este árbol.
import pathlib, sys

WT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(WT / 'borradores'))
import lib  # noqa: E402
from lib import E, box, code, edge, figure, svg, table, text, pin  # noqa: E402,F401
from seqdiag import seq  # noqa: E402,F401

lib.ROOT = WT
SRC = WT / 'borradores' / 'a18src'
JAVA = 'src/main/java/lab/cobros/'
TEST = 'src/test/java/lab/cobros/'


def archivo(path, lang='java'):
    """Un archivo completo, tal como está en borradores/a18src."""
    return code(lang, (SRC / path).read_text(encoding='utf-8').rstrip('\n'), path)


def p(t):
    return f'<p>{t}</p>\n'


def h2(i, t):
    return f'<h2 id="{i}">{t}</h2>\n'


def h3(i, t):
    return f'<h3 id="{i}">{t}</h3>\n'


def ul(items):
    return '<ul>\n' + ''.join(f'<li>{i}</li>\n' for i in items) + '</ul>\n'


def fig(num, cuerpo, pie, arch=False):
    return figure(cuerpo, f'<b>Figura A18.{num}.</b> {pie}', arch)


def lanes(fid, title, desc, rows, h=None):
    """Filas de casillas: rows = [(etiqueta, [(texto, clase_o_capa), ...])]. Para logs y particiones."""
    b = []
    for r, (label, cells) in enumerate(rows):
        y = 16 + r * 62
        b.append(text(20, y + 28, label, 'dg-small'))
        w = min(120, (590 - 8 * (len(cells) - 1)) / max(len(cells), 1))
        for i, (t, kind) in enumerate(cells):
            x = 160 + i * (w + 8)
            if kind in ('dg-box', 'dg-ok', 'dg-bad', 'dg-warnbox', 'dg-box--em'):
                cls = 'dg-box dg-box--em' if kind == 'dg-box--em' else kind
                b.append(f'<rect class="{cls}" x="{x:g}" y="{y}" width="{w:g}" height="46" rx="6"/>')
            else:
                b.append(f'<rect class="dg-layer" style="--c: var(--l-{kind})" x="{x:g}" y="{y}" width="{w:g}" height="46" rx="6"/>')
            parts = t.split('|')
            if len(parts) == 2:
                b.append(text(x + w / 2, y + 20, parts[0], 'dg-tiny', 'middle'))
                b.append(text(x + w / 2, y + 36, parts[1], 'dg-tiny dg-mono', 'middle'))
            else:
                b.append(text(x + w / 2, y + 28, t, 'dg-tiny', 'middle'))
    return svg(fid, 770, h or 16 + len(rows) * 62, title, desc, '\n'.join(b))


def fallo(n, titulo, provoca, pasa, importa, deshaz, antes=None):
    return h3(f'comprueba-f{n}', f'Falla {n}: {titulo}') + lib.fail(n, titulo, provoca, pasa, importa, deshaz, antes)
