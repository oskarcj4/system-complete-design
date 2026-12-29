"""Genera proyectos/ml05-ranker.html.

Se corre desde la raíz del worktree: PYTHONPATH=borradores python borradores/g/ml05.py
"""
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
WT = HERE.parent.parent
sys.path.insert(0, str(WT / 'tools'))
sys.path.insert(0, str(WT / 'borradores'))
import seqdiag  # noqa: E402,F401  (se importa antes que lib para tomar el de esta copia)
import lib  # noqa: E402
from lib import *  # noqa: E402,F401,F403

lib.ROOT = WT                                   # lib.py apunta al checkout principal
lib.SCR = Path(tempfile.gettempdir())           # el fragmento intermedio no se guarda
SRC = WT / 'borradores' / 'ml05src'


def rd(p):
    return (SRC / p).read_text(encoding='utf-8')


P = []
add = P.append
ML0 = 'ml00-laboratorio.html'
ML1 = 'ml01-linea-base.html'
ML2 = 'ml02-comprados-juntos.html'
ML3 = 'ml03-para-ti.html'
ML4 = 'ml04-dos-torres.html'
M42 = '../modules/m42-ml-system-design.html'
M43 = '../modules/m43-datos-recomendacion.html'
M45 = '../modules/m45-recuperacion.html'
M46 = '../modules/m46-ranking.html'
REF = '<span class="badge badge--ref">Diseño de referencia</span>'
DOC = '<span class="badge badge--doc">Documentado</span>'


def W(lang, path, que, quien, entra, sale, where, pseudo, plan):
    return Walk(lang, path, que, quien, entra, sale, where, pseudo).from_file(rd(path), plan).html()


def contra(t):
    return callout('tradeoff', 'Contra la línea base', f'<p>{t}</p>')


for parte in ('ml05_1.py', 'ml05_2.py', 'ml05_3.py'):
    exec((HERE / parte).read_text(encoding='utf-8'))

body = ''.join(P)
check_ids(body)
rc = lib.build({"id": "ml05", "num": "ML05", "file": "ml05-ranker.html", "title": "Un ranker con LightGBM y features sin fugas",
                "desc": "Un ranker sobre MovieLens: features point-in-time en DuckDB, LightGBM binario y LambdaMART, calibración isotónica, NDCG contra la línea base de ML01, una API que calcula las features igual que el lote, y tres fallas provocadas: fuga del futuro, skew de zona horaria y grupos desordenados.",
                "lead": "ML04 junta candidatos; alguien tiene que ponerlos en orden. Aquí entrenas un ranker que mira diez señales de cada par de persona y película, todas calculadas con lo que se sabía en ese instante y ni un segundo más, comparas dos formas de entrenarlo y rompes a propósito las tres cosas que hacen que un ranker parezca bueno sin serlo.",
                "block": "ML System Design", "time": "8 a 10 h", "mods": "M43, M46", "exercises": True}, body, 'ml05')
sys.exit(rc)
