from pathlib import Path
from lib import *

SRC = ROOT / 'borradores' / 'ml04src'
HERE = Path(__file__).resolve().parent


def rd(p):
    return (SRC / p).read_text(encoding='utf-8')


P = []
add = P.append
ML0 = 'ml00-laboratorio.html'
ML1 = 'ml01-linea-base.html'
ML2 = 'ml02-comprados-juntos.html'
ML3 = 'ml03-para-ti.html'
IA5 = 'ia05-docs.html'
M43 = '../modules/m43-datos-recomendacion.html'
M44 = '../modules/m44-modelos-clasicos.html'
M45 = '../modules/m45-recuperacion.html'
REF = '<span class="badge badge--ref">Diseño de referencia</span>'
DOC = '<span class="badge badge--doc">Documentado</span>'


def contra(t):
    return callout('tradeoff', 'Contra la línea base', f'<p>{t}</p>')


for parte in ('ml04_1.py', 'ml04_2.py', 'ml04_3.py'):
    exec((HERE / parte).read_text(encoding='utf-8'))

body = ''.join(P)
check_ids(body)
build({"id": "ml04", "num": "ML04", "file": "ml04-dos-torres.html", "title": "Recuperación con dos torres y búsqueda vectorial",
       "desc": "Un modelo de dos torres en PyTorch sobre MovieLens, entrenado con negativos dentro del lote y la corrección por frecuencia; los vectores de las películas en tres índices de FAISS (exacto, HNSW e IVF-PQ) y en pgvector, medidos contra la búsqueda exacta en recall y latencia; filtros por stock, películas nuevas sin reconstruir el índice, y un informe contra la línea base de ML01.",
       "lead": "Hasta ML03, la lista de una persona salía de puntuar todo el catálogo. Con millones de ítems eso no entra en 25 milisegundos. Aquí entrenas dos redes chicas, una que convierte a la persona en un vector y otra que convierte cada película en otro, guardas los de las películas en un índice de vecinos aproximados, y mides cuánto pierdes por no buscar en todo.",
       "block": "ML System Design", "time": "8 a 10 h", "mods": "M45", "exercises": True}, body, 'ml04')
