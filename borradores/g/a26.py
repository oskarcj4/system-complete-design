# Generador de A26 (una CDN casera). Uso: python borradores/g/a26.py <carpeta para el fragmento>
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WT = HERE.parent.parent                       # raíz del worktree
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(WT / 'tools'))
import lib  # noqa: E402
from lib import *  # noqa: E402,F403

lib.ROOT = WT                                 # lib.py apunta al checkout principal
lib.SCR = Path(sys.argv[1])
SRC = HERE.parent / 'a26src'

DOC = '<span class="badge badge--doc">Documentado</span>'
REF = '<span class="badge badge--ref">Diseño de referencia</span>'
M28 = '../modules/m28-cloudflare.html'
M04 = '../modules/m04-cache.html'
M02 = '../modules/m02-apis.html'
M01 = '../modules/m01-viaje-request.html'
M09 = '../modules/m09-objetos.html'
J = 'src/main/java/lab/cdn/'
T = 'src/test/java/lab/cdn/'
NGX = 'https://nginx.org/en/docs/http/ngx_http_proxy_module.html'
CFC = 'https://developers.cloudflare.com/workers/runtime-apis/cache/'
CFH = 'https://developers.cloudflare.com/workers/reference/how-the-cache-works/'


def rd(p):
    return (SRC / p).read_text(encoding='utf-8').rstrip('\n')


def f(lang, path, src=None):
    """Un archivo completo, idéntico a su fuente."""
    return code(lang, rd(src or path), path)


def fold(summary, *blocks):
    return (f'<details class="solution" data-toc="skip">\n  <summary>{summary}</summary>\n'
            f'  <div class="solution-body">\n' + ''.join(blocks) + '  </div>\n</details>\n')


def doc(url, label):
    return f'<a href="{url}" rel="noopener">{label}</a> {DOC}'


P = []
add = P.append


def p(*ts):
    for t in ts:
        add(f'<p>{t}</p>\n')


def h2(i, t):
    add(f'<h2 id="{i}">{t}</h2>\n')


def h3(i, t):
    add(f'<h3 id="{i}">{t}</h3>\n')


def ul(items):
    add('<ul>\n' + ''.join(f'<li>{i}</li>\n' for i in items) + '</ul>\n')


for parte in ('a26_1.py', 'a26_2.py', 'a26_3.py'):
    exec((HERE / parte).read_text(encoding='utf-8'))

body = ''.join(P)
check_ids(body)
rc = lib.build({
    "id": "a26", "num": "A26", "file": "a26-cdn.html", "title": "Una CDN casera",
    "desc": "Una galería servida desde cerca: un origen en Spring Boot con Cache-Control y ETag, Nginx como caché con clave, stale-while-revalidate, candado contra estampidas y purga sin NGINX Plus, y un Worker de Cloudflare con la Cache API y R2 delante.",
    "lead": "Ocho fotos, tres tamaños y mucha gente mirando. El origen es lento a propósito. Vas a ponerle delante una caché con Nginx y otra en un Worker, a decidir qué se guarda, con qué clave y por cuánto, y a provocar las cuatro formas clásicas de equivocarte: compartir lo privado, confundir variantes, caerte junto con el origen y mandarle cincuenta peticiones iguales a la vez.",
    "block": "Bloque 5", "time": "4 a 6 h", "mods": "M28", "exercises": True}, body, 'a26')
sys.exit(rc)
