"""Construye una lámina Tinycharts para incrustarla en el curso.

  python borradores/laminas/construye.py grpcCocina "Seis comandas" laminas/grpc-cocina.html

Usa el build de la skill instalada (~/.claude/skills/tinycharts, de April Zhu; su código no se copia al repositorio
como fuente) y adapta la página: sin Google Fonts (regla del curso: nada se descarga), en español, lienzo de 1400 x 1000
y sin márgenes de escritorio.
"""
import pathlib, re, sys
skill = pathlib.Path.home() / '.claude/skills/tinycharts/assets'
sys.path.insert(0, str(skill)); sys.dont_write_bytecode = True
import build
aqui = pathlib.Path(__file__).parent
clave, nombre, salida = sys.argv[1:4]
build.build([aqui / f'{clave}.js'], salida, [nombre])
p = pathlib.Path(salida); s = p.read_text(encoding='utf8')
def uno(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a); s = s.replace(a, b)
s = re.sub(r'<link rel="(?:stylesheet|preconnect)" href="https://fonts[^>]*>\n?', '', s)
uno('<!doctype html>', '<!doctype html><html lang="es">')
uno('viewBox="0 0 1400 1400"', 'viewBox="0 0 1400 1000"')
uno('aria-label="Interactive hand-drawn isometric sheet"', f'aria-label="Lámina interactiva: {nombre}. La línea de estado cuenta cada paso."')
uno('Inspired by <a', 'Lámina hecha con Tinycharts, de <a href="https://april-zhu.com" target="_blank" rel="noopener">April Zhu</a>. Inspirada en <a')
uno('</a> by Kevin T. Ngo.', '</a>, de Kevin T. Ngo.')
s = re.sub(r'<span id="ruled">.*?</span>', '<span id="ruled"></span>', s)
s = s.replace('Gaegu,"DM Sans",sans-serif', '"Segoe Print","Bradley Hand","Chalkboard SE","Comic Sans MS",cursive').replace('"Young Serif",Georgia', 'Georgia')
uno('</style>', '''
:root{--desk:#fbf6ec;--paper:#fbf6ec}
text.tt[font-size="16"]{font:500 25px system-ui,-apple-system,"Segoe UI",sans-serif!important;letter-spacing:0!important;text-transform:none!important}
body{padding:0 10px 8px;gap:0;color-scheme:light}
body #holder,body:has(#views:not(:empty)) #holder{width:100%!important}
body #frame{aspect-ratio:auto;height:auto;box-shadow:none;overflow-x:auto!important;overflow-y:hidden!important}
body #frame svg{position:static!important;display:block;width:100%!important;height:auto!important;aspect-ratio:1.4;min-width:620px}
body #panel{position:static!important;width:100%!important;margin:4px 0 0!important;display:flex!important;flex-direction:column!important;align-items:center!important;gap:10px!important}
#actions{justify-content:center}#actions::before{display:none!important}
#actions button{font:500 15px/1.2 system-ui,-apple-system,"Segoe UI",sans-serif!important;min-height:44px;padding:8px 16px!important}
#actions button[aria-pressed=true]{background:var(--red);color:#fffdf6}
body #status{font:500 17px/1.4 system-ui,-apple-system,"Segoe UI",sans-serif!important;text-align:center!important;min-height:48px;flex:none!important}
body #credit{position:static!important;width:100%!important;text-align:center!important;font:12px system-ui,sans-serif!important;margin:2px 0 0!important}
</style>''')
assert 'fonts.g' not in s
p.write_text(s, encoding='utf8', newline='\n'); print(salida, len(s) // 1024, 'KB')
