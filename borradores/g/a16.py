"""Genera proyectos/a16-busqueda.html. Uso: python borradores/g/a16.py"""
import json, pathlib, subprocess, sys, tempfile

from a16_base import WT
import a16_1, a16_2, a16_3

meta = {
    "id": "a16", "num": "A16", "file": "a16-busqueda.html",
    "title": "Búsqueda: de PostgreSQL a Elasticsearch",
    "desc": "Un buscador de recetas con tsvector y pg_trgm, una copia en Elasticsearch desde una outbox, analizador en español y reindexado sin cortes.",
    "lead": "Un buscador de recetas que empieza dentro de PostgreSQL y después suma Elasticsearch, sin perder cambios y sin cortar el servicio al cambiar el índice.",
    "block": "Bloque 4", "time": "6 a 8 h", "mods": "M05, M30", "exercises": True,
}
frag = pathlib.Path(tempfile.mkdtemp()) / 'a16.frag.html'
frag.write_text('<!--META ' + json.dumps(meta, ensure_ascii=False) + ' -->\n'
                + a16_1.parte() + a16_2.parte() + a16_3.parte(), encoding='utf-8', newline='\n')
subprocess.run([sys.executable, str(WT / 'tools' / 'mkguide.py'), str(frag)], check=True)
