# Genera proyectos/a17-cercania.html a partir de borradores/a17src y de los módulos a17_N.py.
# Uso: python borradores/g/a17.py [carpeta_para_el_fragmento]
import json, pathlib, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(HERE.parent))
sys.dont_write_bytecode = True
import lib  # noqa: E402

SRC = HERE.parent / 'a17src'

META = {
    'id': 'a17', 'num': 'A17', 'file': 'a17-cercania.html', 'title': 'Lo que está cerca',
    'desc': 'Repartidores y lugares cerca de ti: PostGIS con geography e índice GiST, los k más cercanos '
            'con <->, ST_DWithin, geocercas, posiciones en vivo en Redis GEO sin repartidores fantasma, '
            'historial escrito en lotes y la versión con un escritor por partición.',
    'lead': 'Vas a responder tres preguntas sobre un mapa: qué lugares tengo cerca, en qué zona estoy y qué '
            'repartidor está a mano ahora mismo. Las dos primeras son de PostGIS. La tercera cambia cada dos '
            'segundos, así que vive en Redis y llega a PostgreSQL en lotes. En el camino vas a mandar las '
            'coordenadas al revés, a dejar un repartidor fantasma, a apagar Redis y a perder un lote a propósito.',
    'block': 'Bloque 4', 'time': '5 a 7 h', 'mods': 'M04, M05', 'exercises': True,
}


def src(path, desde=None, hasta=None):
    """El archivo de a17src, entero o desde la línea que contiene `desde` hasta antes de `hasta`."""
    lines = (SRC / path).read_text(encoding='utf-8').rstrip('\n').split('\n')
    a = 0
    b = len(lines)
    if desde:
        a = next(i for i, ln in enumerate(lines) if desde in ln)
    if hasta:
        b = next(i for i, ln in enumerate(lines) if i > a and hasta in ln)
    return '\n'.join(lines[a:b]).rstrip('\n')


def file(path, lang=None):
    """Un archivo completo con su ruta y su botón de copiar."""
    ext = path.rsplit('.', 1)[-1]
    lang = lang or {'java': 'java', 'sql': 'sql', 'yaml': 'yaml', 'xml': 'xml', 'sh': 'bash', 'lua': 'lua'}.get(ext, 'bash')
    return lib.code(lang, src(path), path)


J = 'src/main/java/lab/cerca/'
T = 'src/test/java/lab/cerca/'


def java(name):
    return file(J + name + '.java')


def test(name):
    return file(T + name + '.java')


def why(dec, desc, mal):
    return lib.why(dec, desc, mal)


def fig(n, fid, w, h, title, desc, body, caption, arch=False):
    return lib.figure(lib.svg(fid, w, h, title, desc, body), f'<b>Figura A17.{n}.</b> {caption}', arch)


def solution(summary, body):
    return (f'<details class="solution" data-toc="skip">\n<summary>{summary}</summary>\n'
            f'<div class="solution-body">\n{body}</div>\n</details>\n')


def build(out_dir=None):
    sys.path.insert(0, str(HERE))
    parts = []
    for name in ('a17_1', 'a17_2', 'a17_3', 'a17_4'):
        if (HERE / f'{name}.py').exists():
            parts.append(__import__(name).body(sys.modules[__name__]))
    body = '\n'.join(parts)
    out_dir = pathlib.Path(out_dir or tempfile.gettempdir())
    frag = out_dir / 'a17.frag.html'
    frag.write_text('<!--META ' + json.dumps(META, ensure_ascii=False) + ' -->\n' + body,
                    encoding='utf-8', newline='\n')
    r = subprocess.run([sys.executable, str(ROOT / 'tools' / 'mkguide.py'), str(frag)], cwd=ROOT)
    if len(parts) == 4:
        lib.check_ids(body)
    return r.returncode


if __name__ == '__main__':
    sys.exit(build(sys.argv[1] if len(sys.argv) > 1 else None))
