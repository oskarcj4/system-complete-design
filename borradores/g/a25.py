# Genera proyectos/a25-docs.html a partir de borradores/a25src. Uso: python -I borradores/g/a25.py [carpeta del fragmento]
import pathlib, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import lib  # noqa: E402

lib.ROOT = HERE.parent.parent                      # este worktree, no el checkout principal
lib.SCR = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp())
sys.path.insert(0, str(lib.ROOT / 'tools'))
from lib import *  # noqa: E402,F403
from seqdiag import seq  # noqa: E402

SRC = lib.ROOT / 'borradores' / 'a25src'
J = 'src/main/java/lab/docs/'
T = 'src/test/java/lab/docs/'
M31 = '../modules/m31-google-docs.html'
REF = '<span class="badge badge--ref">Diseño de referencia</span>'
DOC = '<span class="badge badge--doc">Documentado</span>'
P = []
add = P.append


def rd(p):
    return (SRC / p).read_text(encoding='utf-8')


USADOS = set()


def f(path, lang):
    """Un archivo del proyecto, idéntico a su fuente."""
    USADOS.add(path)
    ident = 'archivo-' + re.sub(r'[^a-z0-9]+', '-', path.lower()).strip('-')
    return f'<p id="{ident}"><code>{E(path)}</code></p>\n' + code(lang, rd(path).rstrip('\n'), path)


def p(t):
    add(f'<p>{t}</p>\n')


def h2(i, t):
    add(f'<h2 id="{i}">{t}</h2>\n')


def h3(i, t):
    add(f'<h3 id="{i}">{t}</h3>\n')


def ul(items):
    add('<ul>\n' + ''.join(f'<li>{i}</li>\n' for i in items) + '</ul>\n')


def fig(svg_text, caption, arch=False):
    add(figure(svg_text, caption, arch))


def endpoint(method, path, badge, desc, secs):
    body = ''.join(f'<p class="ep-sec">{t}</p>\n' + code(lang, src) for t, lang, src in secs)
    add(f'<div class="endpoint">\n<div class="ep-head"><span class="ep-method" data-m="{method}">{method}</span>'
        f'<code class="ep-path">{E(path)}</code>{badge}</div>\n<p class="ep-desc">{desc}</p>\n'
        f'<div class="ep-body">\n{body}</div>\n</div>\n')


for part in ('a25_1.py', 'a25_2.py', 'a25_3.py'):
    exec((HERE / part).read_text(encoding='utf-8'))

body = ''.join(P)
check_ids(body)

# Todo archivo del proyecto está en la página.
todos = {x.relative_to(SRC).as_posix() for x in SRC.rglob('*')
         if x.is_file() and not ({'target', 'data', '__pycache__'} & set(x.relative_to(SRC).parts)) and x.name != '.env'}
assert todos == USADOS, ('faltan', sorted(todos - USADOS), 'sobran', sorted(USADOS - todos))

build({"id": "a25", "num": "A25", "file": "a25-docs.html", "title": "Mini Docs: dos personas, un texto",
       "desc": "Un editor colaborativo en Java y Spring Boot: la función transform de OT con TP1 probado por propiedades, un dueño por documento con lease y época, un log de revisiones con escritura condicional, snapshots en disco o en Cloudflare R2, cursores por WebSocket y una versión con un actor por documento.",
       "lead": "Un editor de texto para dos personas a la vez. Aquí llevas a Java la función que acomoda dos cambios simultáneos, le das a cada documento un solo dueño, y pruebas qué pasa cuando ese dueño se congela, cuando una pestaña llega atrasada, cuando se pierde un snapshot y cuando se corta la red.",
       "block": "Aplicación de conocimiento", "time": "10 a 14 h", "mods": "M31", "exercises": True}, body, 'a25')
