from pathlib import Path
from lib import *

SRC = ROOT / 'borradores' / 'ml03src'
HERE = Path(__file__).resolve().parent


def rd(p):
    return (SRC / p).read_text(encoding='utf-8')


P = []
add = P.append
ML0 = 'ml00-laboratorio.html'
ML1 = 'ml01-linea-base.html'
M04 = '../modules/m04-cache.html'
M42 = '../modules/m42-ml-system-design.html'
M43 = '../modules/m43-datos-recomendacion.html'
M44 = '../modules/m44-modelos-clasicos.html'
ML2 = 'ml02-comprados-juntos.html'
REF = '<span class="badge badge--ref">Diseño de referencia</span>'
DOC = '<span class="badge badge--doc">Documentado</span>'


def contra(t):
    return callout('tradeoff', 'Contra la línea base', f'<p>{t}</p>')


for parte in ('ml03_1.py', 'ml03_2.py', 'ml03_3.py'):
    exec((HERE / parte).read_text(encoding='utf-8'))

body = ''.join(P)
check_ids(body)
build({"id": "ml03", "num": "ML03", "file": "ml03-para-ti.html", "title": "«Para ti» con factorización implícita",
       "desc": "Factorización de matrices para feedback implícito sobre MovieLens: ALS con confianza y BPR con implicit, la elección de factores, regularización y alpha con una validación que no toca la prueba, por qué el modelo recomienda lo que recomienda, una persona nueva sin reentrenar, diversidad con MMR, y un informe contra la línea base de ML01 con intervalos.",
       "lead": "El inicio de la tienda dice «para ti». Detrás no hay una cuenta de pares, como en ML02, sino un vector por persona y otro por película, aprendidos para que el producto entre los dos diga qué le gustará. Los entrenas con dos algoritmos, eliges sus perillas sin mirar la prueba, abres el puntaje para ver de dónde sale, y compruebas si le ganan a lo popular.",
       "block": "ML System Design", "time": "6 a 8 h", "mods": "M44, M53", "exercises": True}, body, 'ml03')
