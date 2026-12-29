# Genera proyectos/a21-chat.html.  Uso: python borradores/g/a21.py <carpeta temporal para el fragmento>
import json, pathlib, subprocess, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from a21_1 import ROOT
import a21_2, a21_3, a21_4

META = {"id": "a21", "num": "A21", "file": "a21-chat.html", "title": "Conversación y streaming",
        "desc": "Un chat propio con Ollama y Spring AI: SSE por Gateway y Nginx, cancelación, ventana con resumen y mensajes en PostgreSQL.",
        "lead": "Un chat propio con un modelo chico: la respuesta llega token por token, se puede detener, y la base recuerda lo que el modelo no.",
        "block": "Bloque 5", "time": "5 a 7 h", "mods": "M16, M17, M20", "exercises": True}

body = (a21_2.intro() + a21_2.infra() + a21_3.pasos() + a21_4.comprueba() + a21_4.hilos() + a21_4.cierre())
out = pathlib.Path(sys.argv[1]) / "a21.frag.html"
out.write_text(f"<!--META {json.dumps(META, ensure_ascii=False)} -->\n{body}", encoding="utf-8", newline="\n")
subprocess.run([sys.executable, str(ROOT / "tools" / "mkguide.py"), str(out)], check=True)
