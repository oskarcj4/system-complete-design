import pathlib
from lib import *  # noqa: F401,F403

SRC = pathlib.Path(__file__).resolve().parent.parent / 'a20src'

def leer(ruta):
    return (SRC / ruta).read_text(encoding='utf-8')

J = 'src/main/java/lab/banco/'
T = 'src/test/java/lab/banco/'

def w(lang, ruta, que, quien, entra, sale, where, pseudo, plan, mostrar=None, origen=None):
    """Recorrido de un archivo. El plan dice dónde empieza cada tramo y dónde va cada marca; los tramos
    de más de 25 líneas se parten solos, de preferencia en una línea en blanco."""
    k = Walk(lang, mostrar or ruta, que, quien, entra, sale, where, pseudo)
    lineas = leer(origen or ruta).rstrip('\n').split('\n')

    def buscar(sub, desde):
        for i in range(desde, len(lineas)):
            if sub in lineas[i]:
                return i
        raise AssertionError((ruta, 'no encuentro', sub))

    marcas, pos = {}, 0
    cortes = [0]
    for n, item in enumerate(plan):
        if n:
            cortes.append(buscar(item[0], cortes[-1] + 1))
        pos = max(pos, cortes[-1])
        for sub, clave in item[1]:
            j = buscar(sub, pos)
            assert j not in marcas, (ruta, 'dos marcas en la misma línea', sub)
            marcas[j] = clave
            pos = j + 1
    cortes.append(len(lineas))
    tramos = []
    for ini, fin in zip(cortes, cortes[1:]):
        while True:
            def peso(h):
                while h > ini and lineas[h - 1] == '':
                    h -= 1
                return (h - ini) + sum(1 for j in marcas if ini <= j < h)
            if peso(fin) <= 25:
                break
            tope = max(h for h in range(ini + 1, fin) if peso(h) <= 25)
            blancos = [h for h in range(ini + 8, tope + 1) if lineas[h - 1] == '']
            corte = blancos[-1] if blancos else tope
            tramos.append((ini, corte))
            ini = corte
        tramos.append((ini, fin))
    for ini, fin in tramos:
        trozo = lineas[ini:fin]
        hueco = 0
        while trozo and trozo[-1] == '':
            trozo.pop()
            hueco += 1
        salida, claves = [], []
        for i, ln in enumerate(trozo):
            if ini + i in marcas:
                salida.append(ln[:len(ln) - len(ln.lstrip())] + '@')
                claves.append(marcas[ini + i])
            salida.append(ln)
        # block() recorta saltos al principio y al final: el hueco se anota aparte.
        k.block('\n'.join(salida), claves, '', hueco)
    a, z = k.full().split('\n'), lineas
    dif = next((i for i, (x, y) in enumerate(zip(a, z)) if x != y), min(len(a), len(z)))
    assert a == z, (ruta, len(a), len(z), dif, a[dif - 2:dif + 3], z[dif - 2:dif + 3])
    return k.html()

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
