# Generador de la guía C2 (pedidos a domicilio). Uso: python borradores/g/c2.py
# Lee el código de borradores/c2src y escribe proyectos/c2-pedidos.html con tools/mkguide.py.
import pathlib, re, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
WT = HERE.parent.parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(WT / 'tools'))
import lib  # noqa: E402
from lib import *  # noqa: E402,F401,F403

# lib.py apunta al checkout principal: aquí se lee y se escribe en este árbol, y el fragmento va a un temporal.
lib.ROOT = WT
lib.SCR = pathlib.Path(tempfile.mkdtemp(prefix='c2-frag-'))

SRC = WT / 'borradores' / 'c2src'
J = 'src/main/java/lab/pedidos/'
T = 'src/test/java/lab/pedidos/'
M04 = '../modules/m04-cache.html'
M05 = '../modules/m05-bases-de-datos.html'
M07 = '../modules/m07-mensajeria.html'
M08 = '../modules/m08-resiliencia.html'
M09 = '../modules/m09-objetos.html'
M27 = '../modules/m27-pagos-stripe.html'
M29 = '../modules/m29-whatsapp.html'
REF = '<span class="badge badge--ref">Diseño de referencia</span>'

P = []
add = P.append
USED = set()
NFIG = [0]


def rd(path):
    return (SRC / path).read_text(encoding='utf-8')


def F(*paths):
    """Archivos completos, tal como están en borradores/c2src."""
    lang = {'.java': 'java', '.xml': 'xml', '.yaml': 'yaml', '.sql': 'sql', '.conf': 'nginx', '.sh': 'bash',
            '.js': 'javascript', '.html': 'html'}
    out = []
    for p in paths:
        assert p not in USED, p
        USED.add(p)
        lg = 'dockerfile' if p == 'Dockerfile' else lang.get(pathlib.PurePosixPath(p).suffix, 'bash')
        out.append(code(lg, rd(p).rstrip('\n'), p))
    return ''.join(out)


def fig(make, caption):
    NFIG[0] += 1
    n = NFIG[0]
    add(figure(make(f'c2f{n}'), f'<b>Figura C2.{n}.</b> {caption}'))


def seqfig(title, desc, actors, msgs, caption):
    fig(lambda i: seq(i, title, desc, actors, msgs), caption)


def flowfig(title, desc, steps, caption, layer='service'):
    fig(lambda i: flow(i, title, desc, steps, layer), caption)


def cmpfig(title, desc, left, right, lt, rt, caption):
    fig(lambda i: compare(i, title, desc, left, right, lt, rt), caption)


def why_(dec, desc, mal):
    add(why(dec, desc, mal))


def h2(sid, t):
    add(f'<h2 id="{sid}">{t}</h2>\n')


def h3(sid, t):
    add(f'<h3 id="{sid}">{t}</h3>\n')


def p(t):
    add(f'<p>{t}</p>\n')


def run(cmd, lang='bash'):
    add(code(lang, cmd))


for part in ('c2_1.py', 'c2_2.py', 'c2_3.py'):
    exec(compile((HERE / part).read_text(encoding='utf-8'), part, 'exec'))

# Cada archivo del proyecto está en la página, una sola vez, y el texto no promete otra cantidad de pruebas.
todos = {f.relative_to(SRC).as_posix() for f in SRC.rglob('*') if f.is_file()}
assert todos == USED, (sorted(todos - USED), sorted(USED - todos))
tests = sum(len(re.findall(r'@Test\b', f.read_text(encoding='utf-8'))) for f in (SRC / 'src/test').rglob('*.java'))
assert tests == 23, tests
body = ''.join(P)
check_ids(body)
rc = build({'id': 'c2', 'num': 'C2', 'file': 'c2-pedidos.html', 'title': 'Pedidos a domicilio',
            'desc': 'Un sistema de pedidos completo con Spring Boot: catálogo con caché, pago idempotente, reparto sin '
                    'asignar dos veces, seguimiento por WebSocket entre réplicas y avisos por cola.',
            'lead': 'Una app de comida para un barrio. Junta caché, colas, pagos y tiempo real, y se prueba rompiéndola '
                    'de cuatro formas.',
            'block': 'Proyecto final', 'time': '10 a 14 h', 'mods': 'M04, M07, M29', 'exercises': True}, body, 'c2')
print('figuras', NFIG[0], 'archivos', len(USED), 'pruebas', tests)
sys.exit(rc)
