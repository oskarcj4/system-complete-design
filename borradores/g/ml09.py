# Genera proyectos/ml09-feed.html. Uso: PYTHONPATH=borradores python borradores/g/ml09.py
import pathlib
import tempfile

import lib
from lib import *

HERE = pathlib.Path(__file__).resolve().parent
WT = HERE.parents[1]
lib.ROOT = WT                                        # la página se escribe en este worktree
lib.SCR = pathlib.Path(tempfile.gettempdir())        # el fragmento no va al repositorio
SRC = WT / 'borradores' / 'ml09src'


def rd(p):
    return (SRC / p).read_text(encoding='utf-8')


P = []
add = P.append
ML0 = 'ml00-laboratorio.html'
ML1 = 'ml01-linea-base.html'
ML2 = 'ml02-comprados-juntos.html'
ML4 = 'ml04-dos-torres.html'
M43 = '../modules/m43-datos-recomendacion.html'
M46 = '../modules/m46-ranking.html'
M47 = '../modules/m47-reranking.html'
M50 = '../modules/m50-serving-recomendacion.html'
M52 = '../modules/m52-feed-video.html'
REF = '<span class="badge badge--ref">Diseño de referencia</span>'
DOC = '<span class="badge badge--doc">Documentado</span>'

for parte in ('ml09_1.py', 'ml09_2.py', 'ml09_3.py'):
    exec((HERE / parte).read_text(encoding='utf-8'))

body = ''.join(P)
check_ids(body)
rc = build({"id": "ml09", "num": "ML09", "file": "ml09-feed.html", "title": "Un feed de punta a punta en 200 ms",
            "desc": "Un feed de películas completo sobre MovieLens: eventos en Redpanda, features en Redis, tres fuentes de candidatos, filtros, un ranker LightGBM y re-ranking, con un límite de tiempo por etapa que suma 200 ms, degradación a lo popular, traces con OpenTelemetry y carga con k6.",
            "lead": "Las guías anteriores construyeron piezas. Aquí las juntas en una sola request que tiene 200 milisegundos, y después le rompes cosas: apagas Redis, haces lento el ranker, vuelves viral una película y sirves un modelo nuevo a una parte de la gente.",
            "block": "ML System Design", "time": "10 a 12 h", "mods": "M50, M52", "exercises": True}, body, 'ml09')
raise SystemExit(rc)
