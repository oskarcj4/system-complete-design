import pathlib
from lib import *  # noqa: F401,F403

SRC = pathlib.Path(__file__).resolve().parent.parent / 'a20src'

def leer(ruta):
    return (SRC / ruta).read_text(encoding='utf-8')

J = 'src/main/java/lab/banco/'
T = 'src/test/java/lab/banco/'

def w(lang, ruta, que, quien, entra, sale, where, pseudo, plan, mostrar=None, origen=None):
    k = Walk(lang, mostrar or ruta, que, quien, entra, sale, where, pseudo)
    return k.from_file(leer(origen or ruta), plan).html()

def entero(lang, ruta, que, quien, entra, sale, where, mostrar=None):
    return whole(lang, mostrar or ruta, leer(ruta), que, quien, entra, sale, where)

def fig(fid, title, desc, w_, h, body, num, cap, arch=False):
    return figure(svg(fid, w_, h, title, desc, body), f'<b>Figura A20.{num}.</b> {cap}', arch)

def flujo(fid, title, desc, pasos, num, cap, layer='service', note=None):
    return figure(flow(fid, title, desc, pasos, layer, note), f'<b>Figura A20.{num}.</b> {cap}')

def dos(fid, title, desc, izq, der, lt, rt, num, cap):
    return figure(compare(fid, title, desc, izq, der, lt, rt), f'<b>Figura A20.{num}.</b> {cap}')

def tiempo(fid, filas, marcas=(), ancho=730, x0=150):
    """Líneas de tiempo: filas = [(rótulo, [(desde, hasta, texto, capa)])], en unidades de 0 a 100."""
    b = []
    esc = (750 - x0) / 100
    for i, (rot, tramos) in enumerate(filas):
        y = 20 + i * 46
        b.append(text(20, y + 21, rot, 'dg-small'))
        for d, h, t, capa in tramos:
            b.append(f'<rect class="dg-layer" style="--c: var(--l-{capa})" x="{x0 + d * esc:g}" y="{y}" width="{(h - d) * esc:g}" height="32" rx="6"/>')
            if t:
                b.append(text(x0 + (d + h) / 2 * esc, y + 21, t, 'dg-tiny', 'middle'))
    y = 20 + len(filas) * 46
    b.append(f'<line class="sim-axis" x1="{x0}" y1="{y}" x2="750" y2="{y}"/>')
    b.append(text(750, y + 18, 'tiempo (sin escala)', 'dg-tiny', 'end'))
    for x, t in marcas:
        px = x0 + x * esc
        b.append(f'<path class="dg-feedback" d="M{px:g} 14 V{y}"/>')
        b.append(text(px, y + 18, t, 'dg-tiny', 'middle'))
    return ''.join(b), y + 30
