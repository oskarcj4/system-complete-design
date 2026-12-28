# Generador de proyectos/a23-whatsapp.html. Uso: python borradores/g/a23.py <carpeta temporal>
import sys
from pathlib import Path

sys.dont_write_bytecode = True
WT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(WT / 'borradores'))
import lib  # noqa: E402
from lib import *  # noqa: E402,F403

lib.ROOT = WT                                     # lib.py trae ROOT fijo al checkout principal
lib.SCR = Path(sys.argv[1]).resolve()
SRC = WT / 'borradores' / 'a23src'
HERE = Path(__file__).resolve().parent


def rd(p):
    return (SRC / p).read_text(encoding='utf-8')


def src(path, lang, origin=None):
    """Un archivo entero, idéntico a su fuente."""
    return code(lang, rd(origin or path).rstrip('\n'), path)


J = 'src/main/java/lab/chat/'
T = 'src/test/java/lab/chat/'
M29 = '../modules/m29-whatsapp.html'
REF = '<span class="badge badge--ref">Diseño de referencia</span>'
DOC = '<span class="badge badge--doc">Documentado</span>'


def fig(n, svg_, cap, arch=False):
    return figure(svg_, f'<b>Figura A23.{n}.</b> {cap}', arch)


P = []
add = P.append
for parte in ('a23_1.py', 'a23_2.py'):
    exec((HERE / parte).read_text(encoding='utf-8'))

body = ''.join(P)
check_ids(body)
sys.exit(build({"id": "a23", "num": "A23", "file": "a23-whatsapp.html", "title": "Mini WhatsApp",
                "desc": "Un chat con WebSocket en tres pods de k3s: registro de sesiones en Redis, buzón en PostgreSQL, enviado, entregado y leído, presencia con TTL y reconexión con jitter, con cuatro fallas provocadas.",
                "lead": "Tres pods, y Ana está conectada a uno y Beto a otro. Vas a construir el camino completo de un mensaje entre los dos, y después a romperlo: matar un pod con sus conexiones, dejar mentiras en el registro, perder confirmaciones y hacer que cientos de clientes vuelvan a la vez. Lo que queda al final es un chat donde ningún mensaje confirmado se pierde, aunque casi todo lo demás pueda fallar.",
                "block": "Bloque 4", "time": "7 a 9 h", "mods": "M29", "exercises": True}, body, 'a23'))
