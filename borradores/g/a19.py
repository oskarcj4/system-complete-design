# Genera proyectos/a19-gitops.html. Uso, desde la raíz del repositorio: python borradores/g/a19.py <carpeta temporal>
import pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
WT = HERE.parent.parent                      # la raíz de este árbol de trabajo
sys.path.insert(0, str(WT / 'tools'))
import seqdiag                               # noqa: E402,F401  (el de este árbol)
sys.path.insert(0, str(HERE.parent))
import lib                                   # noqa: E402
from lib import *                            # noqa: E402,F401,F403

lib.ROOT = WT
lib.SCR = pathlib.Path(sys.argv[1]).resolve()

SRC = WT / 'borradores' / 'a19src'


def rd(p):
    return (SRC / p).read_text(encoding='utf-8')


def arch(lang, path, src=None):
    return code(lang, (rd(src or path)).rstrip('\n'), path)


def tramo(path, desde, hasta=None):
    """Las líneas de un archivo desde la que contiene `desde` hasta antes de la que contiene `hasta`."""
    ls = rd(path).rstrip('\n').split('\n')
    a = next(i for i, l in enumerate(ls) if desde in l)
    b = next((i for i in range(a + 1, len(ls)) if hasta in ls[i]), None) if hasta else len(ls)
    assert b is not None, (path, hasta)
    return '\n'.join(ls[a:b]).rstrip('\n')


N = [0]


def fig(svgs, caption, arch_=False):
    N[0] += 1
    return figure(svgs, f'<b>Figura A19.{N[0]}.</b> {caption}', arch_)


def plegado(resumen, cuerpo):
    return (f'<details class="solution" data-toc="skip">\n<summary>{resumen}</summary>\n'
            f'<div class="solution-body">\n{cuerpo}</div>\n</details>\n')


DOC = '<span class="badge badge--doc">Documentado</span>'
REF = '<span class="badge badge--ref">Diseño de referencia</span>'
M03 = '../modules/m03-balanceo-gateways.html'
M55 = '../modules/m55-appsec.html'
M56 = '../modules/m56-supply-chain.html'
M57 = '../modules/m57-contenedores-k8s.html'

P = []
add = P.append

for parte in ('a19_1.py', 'a19_2.py', 'a19_3.py'):
    exec((HERE / parte).read_text(encoding='utf-8'))

body = ''.join(P)
check_ids(body)
rc = build({"id": "a19", "num": "A19", "file": "a19-gitops.html", "title": "Del commit al clúster",
            "desc": "Un pipeline de GitHub Actions que prueba con Testcontainers, escanea la imagen con Trivy y la publica en GHCR por digest, y Argo CD dentro de un k3s local que la despliega solo leyendo Git, sin abrir el clúster a internet.",
            "lead": "Desplegar a mano es copiar un comando y confiar en que nadie se salte un paso. Vas a hacer que un push recorra solo las pruebas, el escaneo y la publicación de la imagen, y que un clúster en tu máquina, al que nadie de afuera puede entrar, se entere y la despliegue sin cortar el servicio.",
            "block": "Bloque 4", "time": "6 a 8 h", "mods": "M56, M57", "exercises": True}, body, 'a19')
sys.exit(rc)
