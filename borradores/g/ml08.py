# ML08: un A/B y una evaluación contrafactual. Uso: python borradores/g/ml08.py
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'tools'))
sys.path.insert(0, str(HERE.parent))
import lib  # noqa: E402

lib.ROOT = HERE.parent.parent          # lib.py apunta al checkout principal
from lib import *  # noqa: E402,F401,F403

SRC = lib.ROOT / 'borradores' / 'ml08src'
P = []
add = P.append

ML0 = 'ml00-laboratorio.html'
ML1 = 'ml01-linea-base.html'
M49 = '../modules/m49-experimentos.html'
M47 = '../modules/m47-exploracion.html'
M43 = '../modules/m43-datos-recomendacion.html'
DOC = '<span class="badge badge--doc">Documentado</span>'
REF = '<span class="badge badge--ref">Diseño de referencia</span>'


def rd(p):
    return (SRC / p).read_text(encoding='utf-8')


def auto(path, marks, lang='python', limit=24):
    """Plan de bloques: corta antes de una función o clase para no pasar de 26 líneas."""
    ls = rd(path).rstrip('\n').split('\n')
    pos, at = 0, []
    for sub, key in marks:
        j = next(i for i in range(pos, len(ls)) if sub in ls[i])
        at.append((j, sub, key))
        pos = j
    tops = [i for i, l in enumerate(ls) if i and ls[i - 1].strip() == ''
            and l and not l[0].isspace()]
    inner = [i for i, l in enumerate(ls) if i and ls[i - 1].strip() == '' and l.strip()]
    starts = [0]
    while True:
        s = starts[-1]
        need = lambda e: (e - s) + sum(1 for j, _, _ in at if s <= j < e)
        if need(len(ls)) <= limit:
            break
        c = [i for i in tops if i > s and need(i) <= limit] or \
            [i for i in inner if i > s and need(i) <= limit] or \
            [i for i in range(s + 1, len(ls)) if need(i) <= limit]
        starts.append(max(c))
    plan = []
    for k, s in enumerate(starts):
        e = starts[k + 1] if k + 1 < len(starts) else len(ls)
        mm = [(sub, key) for j, sub, key in at if s <= j < e]
        plan.append((ls[s], mm, ''))
    return plan


def W(path, que, quien, entra, sale, where, pseudo, marks, lang='python'):
    w = Walk(lang, path, que, quien, entra, sale, where, pseudo)
    lines_ = rd(path).rstrip('\n').split('\n')
    plan = auto(path, marks, lang)
    # from_file busca el inicio de cada bloque por su texto: se le dan los índices ya calculados
    idx, frm = [], 0
    for item in plan:
        if not idx:
            idx.append(0)
        else:
            idx.append(next(i for i in range(idx[-1] + 1, len(lines_)) if lines_[i] == item[0]))
    n = 0
    for k, (_, mm, _a) in enumerate(plan):
        fin = idx[k + 1] if k + 1 < len(idx) else len(lines_)
        chunk = lines_[idx[k]:fin]
        gap = 0
        while chunk and chunk[-1] == '':
            chunk.pop()
            gap += 1
        out, p, keys = [], 0, []
        for sub, key in mm:
            j = next(i for i in range(p, len(chunk)) if sub in chunk[i])
            out += chunk[p:j]
            out.append(chunk[j][:len(chunk[j]) - len(chunk[j].lstrip())] + '@')
            p = j
            keys.append(key)
        out += chunk[p:]
        w.block('\n'.join(out), keys, '', gap)
    assert w.full() == rd(path).rstrip('\n'), path
    return w.html()


def whole_(lang, path, que, quien, entra, sale, where):
    return whole(lang, path, rd(path), que, quien, entra, sale, where)


def fig(num, svg_, cap, arch=False):
    add(figure(svg_, f'<b>Figura ML08.{num}.</b> {cap}', arch=arch))


for parte in ('ml08_1.py', 'ml08_2.py'):
    exec((HERE / parte).read_text(encoding='utf-8'))

body = ''.join(P)
check_ids(body)
sys.exit(build({
    "id": "ml08", "num": "ML08", "file": "ml08-ab.html",
    "title": "Un A/B y una evaluación contrafactual",
    "desc": "Potencia y tamaño de muestra, un A/B simulado con efecto novedad y SRM, CUPED, y evaluación IPS y SNIPS sobre Open Bandit Dataset con la propensión registrada.",
    "lead": "Tienes un modelo nuevo. Antes de lanzarlo necesitas saber cuántos usuarios hacen falta para ver si es mejor, cómo se lee el experimento sin engañarte y qué se puede saber con los registros que ya tienes, sin mostrarlo a nadie.",
    "block": "ML System Design", "time": "5 a 6 h", "mods": "M49", "exercises": True}, body, 'ml08'))
