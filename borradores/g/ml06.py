"""Genera proyectos/ml06-neo4j.html. Se corre desde cualquier carpeta."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import lib  # noqa: E402

# lib.py apunta a la carpeta principal; aquí se escribe en la raíz de este checkout.
lib.ROOT = HERE.parents[1]
from lib import *  # noqa: E402,F403

SRC = lib.ROOT / 'borradores' / 'ml06src'


def rd(p):
    return (SRC / p).read_text(encoding='utf-8')


P = []
add = P.append
ML0 = 'ml00-laboratorio.html'
ML1 = 'ml01-linea-base.html'
ML2 = 'ml02-comprados-juntos.html'
ML4 = 'ml04-dos-torres.html'
M44 = '../modules/m44-modelos-clasicos.html'
M46 = '../modules/m46-ranking.html'
M48 = '../modules/m48-grafos-amigos.html'
REF = '<span class="badge badge--ref">Diseño de referencia</span>'
DOC = '<span class="badge badge--doc">Documentado</span>'


def W(lang, path, que, quien, entra, sale, where, pseudo, plan):
    return Walk(lang, path, que, quien, entra, sale, where, pseudo).from_file(rd(path), plan).html()


for parte in ('ml06_1.py', 'ml06_2.py', 'ml06_3.py'):
    exec((HERE / parte).read_text(encoding='utf-8'))

body = ''.join(P)
check_ids(body)
sys.exit(build({
    "id": "ml06", "num": "ML06", "file": "ml06-neo4j.html",
    "title": "Personas que quizás conozcas, con Neo4j",
    "desc": "Un grafo social en Neo4j con Graph Data Science sobre ego-Facebook y un grafo sintético: amigos de amigos con vecinos comunes, Jaccard y Adamic-Adar en Cypher, PageRank personalizado y Node Similarity, tope del segundo salto, evaluación escondiendo el 10 % de las aristas, la misma consulta con listas en Redis y filtros de privacidad probados.",
    "lead": "Recomendar amigos es adivinar qué aristas van a aparecer en un grafo. Aquí cargas uno real en Neo4j, le escondes una de cada diez amistades, preguntas a varios métodos quién falta y cuentas cuántas acertaron. Después sacas la base de grafos, haces lo mismo con listas en Redis, y pones delante las reglas que impiden sugerir a quien no debe aparecer.",
    "block": "ML System Design", "time": "8 a 10 h", "mods": "M48", "exercises": True}, body, 'ml06'))
