# ML02, parte 2: endpoints, dependencias, infraestructura y el paso a paso en tres hitos.


def W(lang, path, que, quien, entra, sale, where, pseudo, plan):
    return Walk(lang, path, que, quien, entra, sale, where, pseudo).from_file(rd(path), plan).html()


# ---------------------------------------------------------------- endpoints
add('<h2 id="endpoints">Los endpoints</h2>\n')
add('<p>Como en ML01, hay comandos y una API. Primero los comandos; todos los que reciben <code>--modo</code> usan <code>por-usuario</code> si no dices otra cosa, porque las vecinas se miden con la partición por usuario:</p>\n')
add(table(['Comando', 'Qué hace'], [
    ['<code>uv run reco descargar</code>, <code>convertir</code>, <code>partir</code>, <code>matriz</code> y <code>azar</code>', 'Los del laboratorio de ML00, sin cambios.'],
    ['<code>uv run reco vecinos</code>', 'Calcula las vecinas con el entrenamiento y las guarda en <code>datos/vecinas/&lt;modo&gt;/&lt;medida&gt;-s&lt;soporte&gt;.parquet</code>. Opciones: <code>--medida</code> (una de las cuatro, o <code>todas</code>, por defecto) y <code>--soporte</code> (3 por defecto).'],
    ['<code>uv run reco comprados 1</code>', 'Imprime las vecinas de la película 1, con su puntaje y sus usuarios en común. Opciones: <code>--medida</code> (<code>coseno</code> por defecto), <code>--soporte</code> y <code>--k</code>.'],
    ['<code>uv run reco informe</code>', 'Mide el azar, el conteo de ML01 y tres medidas, más el lift sin soporte, con intervalos. Opciones: <code>--k</code>, <code>--soporte</code> y <code>--fuga</code>.'],
    ['<code>uv run reco barrido</code>', 'Mide una medida (<code>lift</code> por defecto) con seis soportes mínimos.'],
    ['<code>uv run reco publicar</code>', 'Sube las vecinas de la API a Redis.'],
    ['<code>uv run reco servir</code>', 'Levanta la API en <code>127.0.0.1</code>, en el puerto 8000 o el de <code>--puerto</code>.'],
    ['<code>docker compose up -d --wait</code>', 'Levanta Redis y espera a que conteste.'],
    ['<code>uv run python fallas.py fuga</code> o <code>raras</code>', 'Provoca una de las dos fallas de datos.'],
    ['<code>uv run pytest</code>', 'Las 30 pruebas, sin red, sin los datos y sin Redis.'],
]))
add(f'<p>Y la API {REF}. Es un <code>GET</code> porque pedir vecinas no cambia nada (<a href="../modules/m02-apis.html#metodos">M02</a>), y la película va en la ruta porque es el recurso: las vecinas son una propiedad de la película.</p>\n')
add('''<div class="endpoint">
  <div class="ep-head"><span class="ep-method" data-m="GET">GET</span><code class="ep-path">/v1/items/{movie_id}/comprados-juntos</code></div>
  <p class="ep-desc">Las vecinas de una película, de la más parecida a la menos, con la medida de <code>RECO_MEDIDA</code> (coseno por defecto) y el soporte de <code>RECO_SOPORTE</code> (3). Un solo parámetro opcional: <code>k</code>, de 1 a 50, por defecto 10.</p>
  <div class="ep-body">
    <p class="ep-sec">Request</p>
<pre data-lang="http"><code>GET /v1/items/10/comprados-juntos?k=1 HTTP/1.1
Host: 127.0.0.1:8000</code></pre>
    <p class="ep-sec">Respuesta 200, con los datos de juguete de <code>tests/test_api.py</code></p>
<pre data-lang="json"><code>{
  "movieId": 10,
  "titulo": "A",
  "version": "prueba",
  "k": 1,
  "fuente": "memoria",
  "redis": "ok",
  "ms": …,
  "items": [
    {"movieId": 20, "titulo": "B", "juntos": 5, "puntaje": 0.9}
  ]
}</code></pre>
    <p class="ep-sec">Códigos de respuesta</p>
    <ul class="ep-responses">
      <li><span class="st st--2xx">200</span><span>La lista. <code>fuente</code> dice si salió de Redis (<code>redis</code>) o de la tabla en memoria (<code>memoria</code>), y <code>version</code> qué cálculo es. Una película que existe pero no tiene vecinas responde 200 con <code>"items": []</code>: el cliente decide qué mostrar.</span></li>
      <li><span class="st st--4xx">404</span><span>Una película que no está en <code>peliculas.parquet</code>: <code>{"detail": "película desconocida: 999"}</code>.</span></li>
      <li><span class="st st--4xx">422</span><span>Un <code>k</code> fuera de 1 a 50, o un <code>movie_id</code> que no es un número. Lo responde FastAPI antes de llamar a la función.</span></li>
      <li><span class="st st--5xx">503</span><span>Falta el Parquet de vecinas: <code>{"detail": "falta datos/vecinas/por-usuario/coseno-s3.parquet: corre uv run reco vecinos"}</code>.</span></li>
    </ul>
  </div>
</div>
<div class="endpoint">
  <div class="ep-head"><span class="ep-method" data-m="GET">GET</span><code class="ep-path">/salud</code></div>
  <p class="ep-desc">Si la API está viva y si Redis contesta. No carga las vecinas.</p>
  <div class="ep-body">
    <p class="ep-sec">Respuesta 200</p>
<pre data-lang="json"><code>{"api": "ok", "redis": "ok"}</code></pre>
    <p class="ep-sec">Códigos de respuesta</p>
    <ul class="ep-responses">
      <li><span class="st st--2xx">200</span><span>Siempre que la API corra. Con Redis caído, <code>"redis": "caido"</code>.</span></li>
    </ul>
  </div>
</div>
''')
add('<p>El valor de <code>ms</code> depende de tu máquina, y por eso no se muestra: lo mides en el <a href="#paso-api">paso 5</a>.</p>\n')

# ---------------------------------------------------------------- dependencias
add('<h2 id="dependencias">Dependencias</h2>\n')
add(table(['Dependencia', 'Para qué'], [
    ['<code>numpy</code> 2.5.5', 'Las fórmulas de las medidas sobre todos los pares a la vez.'],
    ['<code>pandas</code> 3.1.1', 'Ordenar, agrupar y quedarse con las 50 mejores por película.'],
    ['<code>pyarrow</code> 26.0.1', 'Leer y escribir Parquet.'],
    ['<code>scipy</code> 1.18.1', 'La matriz dispersa y la multiplicación MᵀM.'],
    ['<code>fastapi</code> 0.165.0', 'La API: rutas, validación y dependencias.'],
    ['<code>uvicorn</code> 0.54.0', 'El servidor HTTP que corre la app.'],
    ['<code>redis</code> 8.2.0', 'El cliente de Redis para Python.'],
    ['<code>pytest</code> 9.2.0, <code>hypothesis</code> 6.170.17 y <code>httpx</code> 0.29.0 (grupo <code>dev</code>)', 'Las pruebas; <code>httpx</code> lo usa el <code>TestClient</code>.'],
]))
add('<p>Las versiones se verificaron en PyPI el 26 de noviembre de 2026, y la imagen <code>redis:8.10.2</code> es la de ML01. Son más nuevas que las de ML00 y ML01: cada guía fija las suyas, y un proyecto no depende de otro. Comparado con ML01, vuelve <code>scipy</code> (la matriz) y sale <code>duckdb</code>, porque esta guía no usa <code>reco explorar</code>.</p>\n')
add(W('toml', 'pyproject.toml', 'Declara el proyecto, sus dependencias exactas y el comando <code>reco</code>.', '<code>uv sync</code> y <code>uv run</code>.',
      'Nada: lo escribes una vez.', 'Un entorno con Python 3.13 y diez paquetes, y el comando <code>reco</code>.', 'terminal cli',
      ['Nombrar el proyecto y pedir Python 3.13 o más nuevo.', 'Listar las dependencias del laboratorio, la matriz, la API y Redis, cada una con su versión exacta.',
       'Separar las de prueba en el grupo <code>dev</code>.', 'Crear el comando <code>reco</code> y decir dónde están el paquete y las pruebas, como en ML00.'],
      [('[project]', [('"numpy==', 'numpy, pandas y pyarrow: las del laboratorio.'), ('"scipy==', 'La matriz dispersa de ML00, que aquí es el centro del cálculo.'),
                      ('"fastapi==', 'La API y el servidor que la corre.'), ('"redis==', 'El cliente de Redis. Su versión (8.2.0) no tiene que coincidir con la del servidor (8.10.2).'),
                      ('dev = ', 'Las pruebas, separadas: <code>uv sync</code> las instala, pero no van a producción.')],
        '<p>Lo de abajo es igual que en <a href="ml00-laboratorio.html#dependencias">ML00</a>: el comando <code>reco</code>, el empaquetado con hatchling y dónde busca pytest.</p>\n'),
       ('[project.scripts]', [])]))
add(try_('uv sync', 'uv crea <code>.venv</code>, instala Python 3.13 si no lo tienes y termina con una lista de paquetes instalados. Si dice <code>No solution found</code>, revisa que copiaste las versiones tal cual.'))

# ---------------------------------------------------------------- infraestructura
add('<h2 id="infraestructura">La infraestructura</h2>\n')
add('<p>Un proyecto de Python, una carpeta de datos y un contenedor. Así queda cuando termines:</p>\n')
add(code('bash', '''ml02-comprados-juntos/
├── .python-version, .gitignore, pyproject.toml
├── compose.yaml          Redis en el 56380
├── fallas.py             las fallas: fuga y raras
├── reco/
│   ├── __init__.py
│   ├── config.py         rutas y constantes, con las nuevas
│   ├── cli.py            los once comandos
│   ├── descargar.py, convertir.py, partir.py, matriz.py,
│   │   metricas.py, evaluar.py, azar.py     el laboratorio de ML00
│   ├── popular.py        el conteo de ML01, para comparar y rellenar
│   ├── bootstrap.py      los intervalos de ML01
│   ├── vecinos.py        la co-ocurrencia y las medidas
│   ├── comprados.py      de vecinas a una lista por usuario
│   ├── informe.py        la tabla contra el conteo
│   ├── barrido.py        el soporte contra la cobertura
│   ├── api.py            GET /v1/items/{id}/comprados-juntos
│   └── publicar.py       las vecinas, a Redis
├── tests/
│   ├── test_metricas.py, test_partir.py, test_evaluar.py   de ML00
│   ├── test_bootstrap.py                                   de ML01
│   ├── test_vecinos.py
│   ├── test_comprados.py
│   └── test_api.py
└── datos/                la crean los comandos; no va al repositorio
    ├── crudo/, parquet/, particion/, matriz/    como en ML00
    ├── vecinas/          un Parquet por modo, medida y soporte
    └── informe/          un CSV por corrida'''))
add(f'<p><code>.python-version</code> y <code>.gitignore</code> son los de <a href="{ML0}#infraestructura">ML00</a>, sin cambios:</p>\n')
add(code('bash', '3.13', '.python-version'))
add(code('bash', rd('.gitignore').strip('\n'), '.gitignore'))
add(whole('python', 'reco/__init__.py', rd('reco/__init__.py'), 'Convierte la carpeta <code>reco</code> en un paquete.',
          'Python, hatchling y todos los demás archivos.', 'Nada.', 'Un paquete con una línea de descripción.', 'cli'))
add(whole('yaml', 'compose.yaml', rd('compose.yaml'), 'Levanta Redis como caché: sin disco, con un tope de 128 MB y solo para tu máquina.',
          '<code>docker compose up -d --wait</code>.', 'Nada.', 'Un Redis en <code>127.0.0.1:56380</code>, sano según su healthcheck.', 'redis'))
add(f'<p>Es el <code>compose.yaml</code> de <a href="{ML1}#infraestructura">ML01</a> con dos cambios: el proyecto se llama <code>ml02</code> y el puerto es el 56380, para que los dos puedan correr a la vez. La política <code>noeviction</code> es a propósito: si las listas no caben en 128 MB, Redis rechaza la escritura y <code>publicar</code> lo dice, en lugar de borrar listas en silencio. Con la cuenta de la figura ML02.7, las vecinas ocupan como mucho unos 14 MB en pandas; en Redis ocupan más, porque cada lista va como JSON con sus títulos, y <code>publicar</code> imprime cuánto.</p>\n')
add(errs([('Bind for 127.0.0.1:56380 failed: port is already allocated', 'otro proceso usa el puerto. <code>docker ps</code> te dice cuál; cámbialo en <code>compose.yaml</code> y en <code>RECO_REDIS</code>.'),
          ('dependency failed to start: container ml02-redis-1 is unhealthy', 'Redis no contestó al <code>ping</code> en 60 s. Mira <code>docker compose logs redis</code>.')]))

# ---------------------------------------------------------------- paso a paso
add('<h2 id="paso-a-paso">Paso a paso</h2>\n')
add(hito(1, 3, 70, 'Las vecinas de cada película', 'El laboratorio, la co-ocurrencia y las cuatro medidas. Al final, <code>reco comprados 1</code> te dice qué se ve junto con Toy Story.',
         [('paso-laboratorio', 'El laboratorio, como caja negra'), ('paso-vecinos', 'La co-ocurrencia y las medidas')]))

# ---------- paso 1
add(step('paso-laboratorio', 'Paso 1. El laboratorio de ML00 y ML01, como caja negra',
         step_map('laboratorio cli config crudo parquet particion', 'Un proyecto vacío, ya instalado.',
                  'Los datos descargados y partidos; <code>reco --help</code> con once comandos.',
                  'Desde aquí, todo se mide igual que en ML00 y ML01.', '<a href="#ae-repaso">Lo que viene de ML00 y ML01</a>', 'unos 25 min'), ''))
add(f'<p>Esta guía mide con el laboratorio de ML00 y compara con el conteo de ML01. Si hiciste esas guías, copia sus archivos a este proyecto; si no, están completos en el <a href="#anexo-laboratorio">anexo</a>. No hace falta leerlos: esta guía solo usa lo que sale de la caja.</p>\n')


def caja():
    f = 'fml02n'
    b = []
    b.append(box(20, 60, 150, 56, 'GroupLens', 'ml-latest-small.zip', 'external'))
    b.append('<rect class="dg-frame" x="200" y="16" width="360" height="236" rx="8"/>')
    b.append(text(212, 34, 'el laboratorio (anexo)', 'dg-group'))
    mods = [('descargar.py', 'zip con MD5'), ('convertir.py', 'CSV a Parquet'), ('partir.py', 'train y test por tiempo'),
            ('matriz.py', 'M en CSR'), ('metricas.py, evaluar.py', 'recall, NDCG, cobertura'), ('azar.py', 'el piso'),
            ('popular.py', 'el conteo de ML01'), ('bootstrap.py', 'intervalos de ML01')]
    for k, (a, s) in enumerate(mods):
        x = 212 + (k % 2) * 172
        y = 46 + (k // 2) * 50
        b.append(f'<rect class="dg-layer" style="--c: var(--l-service)" x="{x}" y="{y}" width="164" height="40" rx="6"/>')
        b.append(text(x + 8, y + 17, a, 'dg-small'))
        b.append(text(x + 8, y + 32, s, 'dg-tiny'))
    b.append(edge(f, 'M170 88 H198'))
    b.append(edge(f, 'M560 134 H572'))
    for k, (a, s) in enumerate([('partir.cargar(modo)', 'train y test'), ('matriz.construir(train)', 'M, usuarios, ítems'),
                                ('evaluar.por_usuario', 'una fila por usuario'), ('popular.recomendador', 'el relleno'),
                                ('bootstrap.diferencia', 'contra el conteo')]):
        y = 26 + k * 46
        b.append(f'<rect class="dg-box" x="576" y="{y}" width="184" height="38" rx="6"/>')
        b.append(text(584, y + 16, a, 'dg-tiny dg-mono'))
        b.append(text(584, y + 31, s, 'dg-tiny'))
    return svg(f, 770, 268, 'El laboratorio como caja negra',
               'A la izquierda, GroupLens. En el centro, ocho módulos: descargar, convertir, partir, matriz, metricas y evaluar, azar, popular y bootstrap. '
               'A la derecha, las cinco funciones que usa esta guía: partir.cargar, matriz.construir, evaluar.por_usuario, popular.recomendador y bootstrap.diferencia.', '\n'.join(b))


add(figure(caja(), '<b>Figura ML02.L.</b> Lo que entra, los módulos y las cinco funciones que esta guía llama. <code>popular.py</code> es una versión corta de la de ML01: solo el conteo.'))
add(table(['Archivo', 'Qué usa esta guía de él', 'En el anexo'], [
    ['<code>reco/descargar.py</code>, <code>convertir.py</code>', '<code>reco descargar</code> y <code>convertir</code>', '<a href="#anexo-datos">Los datos</a>'],
    ['<code>reco/partir.py</code>, <code>matriz.py</code>', '<code>partir.cargar(modo)</code> y <code>matriz.construir(train)</code>', '<a href="#anexo-particion">La partición y la matriz</a>'],
    ['<code>reco/metricas.py</code>, <code>evaluar.py</code>, <code>azar.py</code>, <code>bootstrap.py</code>', 'Medir una lista por usuario, el piso y los intervalos', '<a href="#anexo-medir">Medir</a>'],
    ['<code>tests/test_metricas.py</code>, <code>test_partir.py</code>, <code>test_evaluar.py</code>, <code>test_bootstrap.py</code>', 'Dieciséis pruebas que siguen valiendo', '<a href="#anexo-pruebas">Las pruebas</a>'],
]))
add('<p>Tres archivos cambian, y van completos aquí: <code>popular.py</code> (solo el conteo de ML01), <code>config.py</code> y <code>cli.py</code>.</p>\n')
add(whole('python', 'reco/popular.py', rd('reco/popular.py'), 'El conteo de ML01: cuántos positivos tiene cada película, y un recomendador que devuelve las más contadas que no viste.',
          '<code>informe.py</code> (la fila de referencia) y <code>comprados.py</code> (el relleno).', 'El entrenamiento.', 'Una serie ordenada y una función con la firma del evaluador.', 'laboratorio'))
add(f'<p>Es el <a href="{ML1}#paso-popular">paso 2 de ML01</a> sin el decaimiento, la bayesiana ni el género: el conteo fue la vara, y es la única que esta guía necesita. El desempate por <code>movieId</code> hace que dos corridas den la misma lista.</p>\n')
add(W('python', 'reco/config.py', 'Junta las rutas y las constantes que comparten todos los pasos.', 'Todos los módulos.',
      'Variables de entorno opcionales: <code>RECO_DATOS</code>, <code>RECO_UMBRAL</code>, <code>RECO_SOPORTE</code>, <code>RECO_MEDIDA</code> y <code>RECO_REDIS</code>.',
      'Constantes.', 'config',
      ['Decir dónde viven los datos y sus carpetas, con dos nuevas: vecinas e informe.', 'Copiar las constantes del laboratorio: la descarga, el positivo, la fracción de prueba, k y los remuestreos.',
       'Sumar las de esta guía: las medidas, el soporte, cuántas vecinas guardar, la medida de la API y la dirección de Redis.'],
      [('"""', [('DATOS = Path', 'La raíz de los datos, que se puede mover con <code>RECO_DATOS</code>; las pruebas no la usan.'),
                ('VECINAS =', '<code>vecinas/</code> y <code>informe/</code> son de esta guía; las demás, del laboratorio.'),
                ('URL_ZIP', 'La descarga de ML00, con su MD5 para comprobar que el zip llegó entero.'),
                ('UMBRAL_POSITIVO', 'El positivo (4.0 o más), la fracción de prueba, k y los mil remuestreos de ML01.')]),
       ('MEDIDAS =', [('MEDIDAS =', 'Las cuatro medidas de <a href="#ae-medidas">Antes de empezar</a>.'),
                      ('SOPORTE_MIN', 'El soporte mínimo, 3 por defecto. Lo cambias sin tocar el código: <code>RECO_SOPORTE=5 uv run reco vecinos</code>.'),
                      ('VECINOS = 50', 'Cuántas vecinas se guardan por película, y el tope de <code>k</code> en la API.'),
                      ('MEDIDA_API', 'La medida que sirve la API. Se elige con el informe, no con el gusto.'),
                      ('REDIS_URL', 'Redis en el 56380, el puerto de <code>compose.yaml</code>.')])]))
add(W('python', 'reco/cli.py', 'Define los once comandos <code>reco</code> y le pasa a cada uno sus opciones.', 'Tu terminal, con <code>uv run reco …</code>.',
      'Los argumentos de la línea de comandos.', 'Lo que imprima cada comando.', 'cli terminal',
      ['Escribir una función corta por comando que importa su módulo y lo llama.', 'Armar el analizador con un subcomando por función.',
       'Darles <code>--modo</code> a los que leen la partición, con <code>por-usuario</code> por defecto.', 'Leer los argumentos y llamar a la función del comando.'],
      [('"""', [('MODOS =', 'Las dos particiones de ML00.'), ('def _descargar', 'Cada comando importa su módulo adentro: <code>reco --help</code> arranca sin cargar pandas ni scipy.')]),
       ('def _matriz', [('def _matriz', '<code>matriz</code> y <code>azar</code> son del laboratorio.'), ('def _vecinos', 'Con <code>--medida todas</code>, calcula y guarda las cuatro, una después de otra.')]),
       ('def _comprados', [('tabla = pd.read_parquet', 'Lee el Parquet que dejó <code>reco vecinos</code>; si no existe, pandas dice <code>FileNotFoundError</code> con la ruta.'),
                           ('for f in tabla', 'Una línea por vecina: puntaje, usuarios en común, id y título.')]),
       ('def _informe', [('def _informe', 'El informe, con las opciones tal cual.'), ('def _barrido', 'El barrido de soportes.'), ('def _publicar', 'Publicar, sin opciones: usa la medida y el soporte de la API.'),
                         ('uvicorn.run', 'La API escucha solo en <code>127.0.0.1</code>.')]),
       ('def _modo', [('def _modo', '<code>por-usuario</code> por defecto: es la partición en la que cada usuario tiene pasado y futuro.'),
                      ('sub.add_parser("descargar"', 'Dos comandos sin opciones.'), ('for nombre, f, ayuda', 'Tres comandos del laboratorio con <code>--modo</code>.')]),
       ('sub.add_parser("vecinos"', [('sub.add_parser("vecinos"', '<code>reco vecinos</code> calcula las cuatro medidas si no dices cuál.'),
                                    ('sub.add_parser("comprados"', 'La película va como argumento posicional: <code>reco comprados 1</code>.')]),
       ('sub.add_parser("informe"', [('sub.add_parser("informe"', '<code>--fuga</code> calcula las vecinas con la prueba incluida: la falla 1.'),
                                    ('sub.add_parser("barrido"', 'El barrido usa el lift por defecto, la medida más sensible al soporte.'),
                                    ('sub.add_parser("publicar"', 'Publicar y servir no reciben <code>--modo</code>: la API usa siempre la partición por usuario.'),
                                    ('a = p.parse_args', 'argparse valida las opciones y llama a la función del comando.')])]))
add(predict('ml02-p-laboratorio'))
add(try_('''uv run reco --help
uv run reco descargar
uv run reco convertir
uv run reco partir''', 'La ayuda lista los once comandos entre llaves. <code>descargar</code> imprime <code>datos en datos/crudo/ml-latest-small</code>; <code>partir</code>, sin <code>--modo</code>, escribe <code>datos/particion/por-usuario/</code>. Las salidas de cada comando están explicadas en el <a href="#anexo-laboratorio">anexo</a> y en ML00.'))
add(errs([('ModuleNotFoundError: No module named \'reco.descargar\'', 'falta copiar un archivo del laboratorio. La tabla de arriba dice cuáles son.'),
          ('FileNotFoundError: datos/particion/por-usuario/train.parquet', 'corre <code>uv run reco partir</code>; los demás comandos leen la partición.')]))

# ---------- paso 2
add(step('paso-vecinos', 'Paso 2. La co-ocurrencia y las cuatro medidas',
         step_map('vecinos particion dvecinas', 'La partición por usuario.', 'Cuatro Parquet en <code>datos/vecinas/por-usuario/</code>, uno por medida.',
                  'Hasta aquí, cada película era una columna; ahora tiene una lista de 50 vecinas.', '<a href="#ae-coocurrencia">La co-ocurrencia</a> y <a href="#ae-medidas">las medidas</a>', 'unos 45 min'), ''))
add('<p>Un solo archivo hace todo el cálculo. Lee el entrenamiento, arma M con la función del laboratorio, multiplica, mide, filtra y se queda con las 50 mejores. Es el archivo central de la guía, y por eso va con más detalle.</p>\n')
add(W('python', 'reco/vecinos.py', 'Calcula, para cada película, sus 50 vecinas con una de las cuatro medidas, y las guarda en Parquet.',
      '<code>reco vecinos</code>, <code>informe.py</code>, <code>barrido.py</code>, <code>fallas.py</code> y la API, que lee su ruta.',
      'El entrenamiento de una partición, una medida y un soporte.', 'Una tabla con <code>movieId</code>, <code>vecino</code>, <code>juntos</code> y <code>puntaje</code>.', 'vecinos dvecinas',
      ['Armar M con los positivos y calcular C = MᵀM; guardar la diagonal aparte y borrarla.', 'Pasar C a una lista de pares (i, j, juntos) y descartar los que no llegan al soporte.',
       'Calcular el puntaje de cada par con la medida pedida.', 'Ordenar por película y puntaje, y quedarse con las 50 primeras de cada una.',
       'Traducir las posiciones de la matriz a ids de película y guardar el Parquet.'],
      [('"""', [('def coocurrencia', 'Recibe M en CSR (una fila por usuario) y devuelve C y n.'),
                ('c = sparse.csr_array(m.T @ m)', 'La multiplicación dispersa: scipy solo recorre los positivos que existen. El resultado se vuelve a envolver en CSR para indexarlo rápido.'),
                ('n = c.diagonal()', 'La diagonal son los positivos de cada película: se copia antes de tocar C.'),
                ('c.eliminate_zeros()', 'Restar la diagonal deja ceros guardados; esta línea los saca, y una película deja de ser su propia vecina.')]),
       ('def medir', [('coo = c.tocoo()', 'COO es otro formato disperso: tres arreglos, fila, columna y valor. Es cómodo para operar sobre todos los pares de una vez.'),
                      ('ok = juntos >= soporte', 'El soporte mínimo: una máscara de verdadero o falso, y después se quedan solo los pares que pasan.'),
                      ('ni, nj =', 'Los positivos de las dos películas de cada par, sacados de n con los índices.'),
                      ('if medida == "conteo"', 'Las cuatro fórmulas de <a href="#ae-medidas">la tabla</a>, sobre arreglos enteros: numpy las hace par por par sin un bucle de Python.'),
                      ('raise ValueError', 'Una medida mal escrita falla fuerte, en lugar de devolver una tabla vacía.'),
                      ('return pd.DataFrame({"i"', 'Todavía son posiciones en la matriz (i, j), no ids.')]),
       ('def top_k', [('sort_values', 'Ordena por película, puntaje de mayor a menor y, para empatar, por la posición de la vecina. Como los ítems de <code>matriz.construir</code> están ordenados por id, es lo mismo que desempatar por id.'),
                      ('groupby("i").head(k)', 'Las primeras k filas de cada película, en el orden de arriba.'),
                      ('"movieId": items[', 'De posición a id: <code>items</code> es el arreglo ordenado de ids que devolvió <code>matriz.construir</code>.'),
                      ('"juntos": df', '<code>juntos</code> vuelve a ser un entero; el puntaje queda en float64.'),
                      ('def calcular', 'Las tres cosas en orden, sin tocar el disco: así lo usan el informe y el barrido.')]),
       ('def ruta', [('def ruta', 'Un archivo por modo, medida y soporte: cambiar el soporte no pisa el cálculo anterior.'),
                     ('train, _ = partir.cargar', 'Solo el entrenamiento. Si aquí entrara la prueba, las vecinas conocerían el futuro: es la falla 1.'),
                     ('print(f"{medida}, soporte', 'Tres números para anotar: filas, películas con vecinas y memoria de la tabla.')])]))
add(pydef('<code>m.T @ m</code> es la multiplicación de matrices: <code>@</code> es el operador de Python para eso y <code>.T</code> la transpuesta. Con arreglos de scipy, los dos funcionan sobre matrices dispersas sin volverlas densas. <code>arreglo[mascara]</code> se queda con los elementos donde la máscara es verdadera; <code>n[i]</code>, con un arreglo de índices <code>i</code>, devuelve un arreglo con <code>n</code> leído en cada posición.'))
add(predict('ml02-p-coseno'))
add(try_('''uv run reco vecinos
uv run reco comprados 1''', 'Por cada medida, cuatro líneas: <code>coseno, soporte 3: … filas</code>, <code>películas con vecinas: … de … (… %)</code>, la memoria en MB y la ruta. Anota las cuatro. <code>comprados 1</code> imprime <code>1  Toy Story (1995)</code> y debajo hasta diez vecinas con su coseno, sus usuarios en común, su id y su título. Si la memoria pasa de 13.6 MB, algo está mal: es el máximo de la figura ML02.7.'))
add(callout('def', 'Lee la salida', '<p>Mira las vecinas de Toy Story y pregúntate si tienen sentido. Después corre <code>uv run reco comprados 1 --medida conteo</code> y <code>--medida lift</code>. Con el conteo deberías ver películas muy populares que no tienen mucho que ver con Toy Story; con el lift, películas que casi nadie vio. La diferencia entre las tres listas es lo que la <a href="#ae-medidas">tabla de medidas</a> anticipa.</p>'))
add(errs([('ValueError: medida desconocida: pearson', 'la medida no es ninguna de las cuatro. <code>--medida</code> solo acepta las de <code>config.MEDIDAS</code>.'),
          ('KeyError: 1', 'en <code>comprados</code>: esa película no está en <code>peliculas.parquet</code>. Usa un id que exista.')]))
add(done(['El laboratorio descarga, convierte y parte.', 'Cada película tiene sus vecinas, con cuatro medidas, en Parquet.', '<code>reco comprados</code> muestra las vecinas de cualquier película.'],
         'uv run reco comprados 260 --k 5', '<code>260  Star Wars: Episode IV - A New Hope (1977)</code> y cinco vecinas con su coseno. Si hay menos de cinco, esa película tiene pocas vecinas con soporte 3.'))

# ---------- hito 2
add(hito(2, 3, 80, 'Medir contra la línea base', 'De vecinas a una lista por usuario, y el informe que dice si le gana al conteo, con intervalos.',
         [('paso-recomendar', 'De vecinas a una lista'), ('paso-informe', 'El informe y el barrido')]))

# ---------- paso 3
add(step('paso-recomendar', 'Paso 3. De vecinas a una lista por usuario',
         step_map('comprados laboratorio', 'La tabla de vecinas y los positivos del entrenamiento.', 'Una función <code>recomendar(usuario, vistos, k)</code> que el evaluador sabe medir.',
                  'Las vecinas eran de películas; ahora hay una lista por persona.', '<a href="#ae-recomendar">De vecinas a una lista</a>', 'unos 30 min'), ''))
add(W('python', 'reco/comprados.py', 'Convierte la tabla de vecinas en un recomendador con la firma del evaluador de ML00.',
      '<code>informe.py</code> y <code>barrido.py</code>.', 'La tabla de vecinas, los positivos de cada usuario y, opcional, un relleno.',
      'Una función que recibe usuario, vistos y k, y devuelve una lista de ids.', 'comprados',
      ['Pasar la tabla a un diccionario: de cada película, su lista de (vecina, puntaje).', 'Juntar los positivos de cada usuario: sus semillas.',
       'Para cada semilla, sumar el puntaje de cada vecina que el usuario no vio; ordenar.', 'Cortar en k y, si faltan, completar con el relleno sin repetir.'],
      [('"""', [('def por_pelicula', 'Un diccionario para leer las vecinas de una semilla en tiempo constante, sin filtrar el DataFrame cada vez.'),
                ('def positivos_de', 'Las semillas: los positivos del entrenamiento, con el mismo umbral que la matriz.')]),
       ('def puntuar', [('if v not in vistos', 'Lo que ya vio no se recomienda; tampoco las otras semillas, porque también están en <code>vistos</code>.'),
                        ('puntaje[v] =', 'La suma: una vecina de dos semillas junta los dos puntajes.'),
                        ('return sorted', 'De mayor a menor y, para empatar, por id: la lista es la misma en cada corrida.')]),
       ('def recomendador', [('tabla = por_pelicula', 'El diccionario se arma una vez, afuera de la función que se llama por usuario.'),
                             ('lista = [v for v', 'Las k mejores de la suma.'),
                             ('if relleno is not None', 'El relleno recibe lo visto más lo ya recomendado, y solo las posiciones que faltan.'),
                             ('def con_relleno', 'Lo que usa el informe: las vecinas, con el conteo de ML01 como relleno.')])]))
add(pydef('<code>recomendador</code> devuelve una función definida adentro, <code>recomendar</code>, que recuerda <code>tabla</code>, <code>positivos</code> y <code>relleno</code>: es una clausura, como el recomendador de lo popular de ML01. <code>positivos.get(usuario, ())</code> devuelve una tupla vacía si el usuario no tiene positivos, y el bucle no hace nada.'))
add(why('Sumar los puntajes de cada semilla.', 'Quedarse con el máximo, o promediar. El máximo ignora que una película aparece cerca de varias de tus favoritas; el promedio castiga a quien tiene muchas semillas.',
        'Un usuario con 300 positivos suma vecinas de 300 películas, y la lista se parece a lo popular: lo que es vecino de todo gana. Lo ves en el informe si el coseno casi no se separa del conteo.'))
add(predict('ml02-p-recomendar'))
add(try_('uv run pytest tests/test_comprados.py -q', '<code>4 passed</code>. La primera prueba es la cuenta de la figura ML02.8.'))

# ---------- paso 4
add(step('paso-informe', 'Paso 4. El informe y el barrido',
         step_map('informe barrido dinforme', 'La partición por usuario.', 'Una tabla de seis filas con intervalos, y otra de seis soportes.',
                  'Aquí se decide si comprados juntos le gana a lo popular.', f'<a href="{ML1}#ae-pareada">La diferencia pareada</a>, de ML01', 'unos 50 min'), ''))
add(f'<p>El informe es el de <a href="{ML1}#paso-informe">ML01</a> con otras filas: el azar, el conteo, tres medidas y el lift sin soporte, para ver cuánto cuesta no filtrar. La columna nueva, <code>ndcg_vs_conteo</code>, es la <a href="{ML1}#ae-pareada">diferencia pareada</a> contra el conteo, usuario por usuario, con su intervalo.</p>\n')
add(W('python', 'reco/informe.py', 'Mide seis recomendadores con el mismo evaluador y los compara con el conteo.', '<code>reco informe</code> y <code>fallas.py fuga</code>.',
      'Un modo, k, el soporte y si hay fuga.', 'Una tabla impresa y un CSV en <code>datos/informe/</code>.', 'informe dinforme',
      ['Armar los seis recomendadores: azar, conteo, coseno, Jaccard, lift y lift sin soporte.', 'Medir cada uno usuario por usuario y comprobar que todos tienen los mismos usuarios en el mismo orden.',
       'Resumir cada uno con su media, su intervalo y su diferencia contra el conteo.', 'Imprimir y guardar.'],
      [('"""', [('catalogo =', 'El azar elige entre las películas del entrenamiento, como en ML00.'), ('"conteo": popular', 'La línea base, que es también la referencia de la diferencia.'),
                ('for medida in ("coseno"', 'Las vecinas se calculan con <code>base</code>, que es el entrenamiento salvo con fuga; el relleno, siempre con el entrenamiento.'),
                ('lift-sin-soporte', 'El lift con soporte 1, para medir lo que hace el soporte.')]),
       ('def tablas', [('base = pd.concat', 'La fuga a propósito: con <code>--fuga</code>, las vecinas ven también la prueba.'),
                       ('out = {nombre', 'El evaluador de ML00: una fila por usuario con su recall y su NDCG.'),
                       ('assert (t["userId"]', 'La diferencia pareada necesita los mismos usuarios en el mismo orden; si no, el assert lo dice con el nombre de la variante.')]),
       ('def resumir', [('ref = out["conteo"]', 'La referencia de la columna nueva.'), ('rlo, rhi', 'El intervalo de cada media, con el bootstrap de ML01.'),
                        ('dif, dlo, dhi', 'La media de la diferencia y su intervalo: si no cruza el cero, la diferencia no es suerte del sorteo de usuarios.'),
                        ('"ndcg_vs_conteo"', 'Con signo: <code>+</code> le gana al conteo, <code>-</code> pierde.')]),
       ('def informe', [('titulo =', 'El título dice el modo, k, el soporte y si hay fuga, para que una tabla con fuga no se confunda.'),
                        ('ruta = config.INFORME', 'Un CSV por combinación: correr de nuevo con otro soporte no pisa el anterior.')])]))
add(predict('ml02-p-informe'))
add(try_('uv run reco informe', 'Tarda más que el de ML01: calcula las vecinas cuatro veces. Una tabla de seis filas con <code>variante</code>, <code>usuarios</code>, <code>recall</code>, <code>ndcg</code>, <code>ndcg_vs_conteo</code> y <code>cobertura</code>, y <code>guardado en datos/informe/por-usuario-k10-s3.csv</code>. La fila del conteo dice <code>+0.0000 [+0.0000, +0.0000]</code>. Anota el resto: cómo leerlo está en <a href="#comprueba-informe">El informe, leído</a>.'))
add(contra('Si ninguna medida tiene un intervalo de <code>ndcg_vs_conteo</code> que quede entero por encima de cero, comprados juntos no le gana a lo popular en esta métrica, y la guía no esconde ese resultado. Puede pasar: la partición por usuario examina las últimas películas de cada uno, y lo popular acierta mucho. Lo que sí cambia siempre es la cobertura, y ese número también se anota.'))
add('<p>El barrido responde la pregunta del <a href="#ae-soporte">soporte mínimo</a>: cuánto se pierde al subirlo.</p>\n')
add(W('python', 'reco/barrido.py', 'Mide una medida con seis soportes mínimos.', '<code>reco barrido</code>.', 'Un modo y una medida (lift por defecto).',
      'Una tabla con filas, películas con vecinas, NDCG y cobertura por soporte, y un CSV.', 'barrido dinforme',
      ['Para cada soporte de 1 a 20, calcular las vecinas y medirlas con relleno.', 'Anotar cuántas filas quedan, qué fracción de películas tiene vecinas, el NDCG y la cobertura.', 'Imprimir y guardar.'],
      [('"""', [('SOPORTES =', 'Seis valores, de no filtrar nada a pedir 20 usuarios en común.')]),
       ('def barrido', [('for s in SOPORTES', 'Cada vuelta recalcula todo: seis veces el trabajo del paso 2.'),
                        ('"con_vecinas"', 'La fracción de películas del entrenamiento que tienen al menos una vecina.'),
                        ('out.to_csv', 'Un CSV por medida y modo.')])]))
add(try_('uv run reco barrido', 'Seis filas, de soporte 1 a 20. <code>filas</code> y <code>con_vecinas</code> tienen que bajar a medida que sube el soporte: más exigencia, menos pares. El NDCG no tiene por qué ser monótono; anota dónde está el máximo.'))
add(errs([('AssertionError: lift: otros usuarios', 'un recomendador devolvió filas para otros usuarios. Si cambiaste <code>evaluar.py</code>, vuelve a copiarlo del anexo.'),
          ('MemoryError', 'el soporte 1 con el lift guarda muchos pares. Cierra otros programas o sube el soporte mínimo del barrido a 2.')]))
add(done(['Una lista por usuario, armada con vecinas y completada con lo popular.', 'Un informe que compara seis recomendadores con intervalos.', 'El precio de cada soporte, en una tabla.'],
         'ls datos/informe/', '<code>barrido-lift-por-usuario.csv</code> y <code>por-usuario-k10-s3.csv</code>.'))

# ---------- hito 3
add(hito(3, 3, 60, 'Servir las vecinas', 'La API que lee de Redis o de memoria, y el comando que publica las listas antes de que lleguen las requests.',
         [('paso-api', 'La API'), ('paso-publicar', 'Publicar en Redis')]))

# ---------- paso 5
add(step('paso-api', 'Paso 5. La API',
         step_map('api redis dvecinas curl', 'El Parquet de vecinas con la medida de la API.', 'Una API en <code>127.0.0.1:8000</code> que responde con o sin Redis.',
                  'Las vecinas se pueden pedir por HTTP.', '<a href="#ae-publicar">Publicar antes</a>', 'unos 35 min'), ''))
add(f'<p>La API es la de <a href="{ML1}#paso-api">ML01</a> con dos cambios: la lista depende de la película, y ya está calculada, así que Redis no tiene TTL y la clave lleva la versión. La caché sigue siendo opcional: con un timeout de 200 ms y sin reintentos, si Redis no contesta la API responde desde memoria.</p>\n')
add(W('python', 'reco/api.py', 'Sirve las vecinas de una película, desde Redis o desde la tabla en memoria.', '<code>reco servir</code>, <code>publicar.py</code> (que reusa <code>Datos</code> y <code>Cache</code>) y <code>test_api.py</code>.',
      'Una request <code>GET</code> con el id de la película y <code>k</code>.', 'JSON con las vecinas, su fuente y la versión.', 'api redis dvecinas',
      ['Al primer pedido, leer el Parquet de la medida de la API y armar una lista por película, con títulos.', 'Calcular la versión con la medida, el soporte y la hora del archivo.',
       'Leer la clave de Redis; si no está, tomar la lista de memoria y escribirla si Redis contesta.', 'Responder con las primeras k.'],
      [('"""', [('from redis.backoff', 'Sin reintentos: si Redis no contesta en 200 ms, se sigue sin él. Es la misma decisión que en ML01.'),
                ('app = FastAPI', 'La app; <code>reco servir</code> la carga por nombre.')]),
       ('class Datos', [('self.titulos =', 'Todos los títulos, para validar el id y nombrar a las vecinas.'),
                        ('self.listas = {}', 'Una lista por película, armada una vez: la request solo la lee.'),
                        ('"puntaje": round', 'Cuatro decimales bastan para mostrar, y el JSON pesa menos.'),
                        ('def clave', 'La clave versionada: <code>cj:coseno-s3-1764000000:1</code>, por ejemplo.')]),
       ('class Cache', [('socket_timeout=0.2', 'Conectarse y leer tienen 200 ms cada uno.'),
                        ('except redis.RedisError:', 'Cualquier error de Redis se vuelve «no está, y Redis no contesta».'),
                        ('def guardar', 'Sin TTL: la lista vale hasta que cambie la versión.')]),
       ('@lru_cache', [('if not ruta.exists()', 'Sin el Parquet, 503 con el comando que falta.'),
                       ('version = f', 'La versión cambia si recalculas: la hora de modificación del archivo, en segundos.'),
                       ('def cache', 'Una sola conexión para toda la app.')]),
       ('@app.get("/salud")', [('_, ok = c.leer("salud")', 'Lee una clave cualquiera solo para saber si Redis contesta.'),
                               ('k: Annotated', 'De 1 a 50; fuera de eso, FastAPI responde 422 sin entrar a la función.')]),
       ('if movie_id not in d.titulos', [('raise HTTPException(status_code=404', 'Una película que no existe es un 404; una que existe sin vecinas, una lista vacía.'),
                                        ('lista, redis_ok = c.leer', 'Primero Redis.'), ('if lista is None', 'Si no estaba, la tabla en memoria.'),
                                        ('if redis_ok:', 'Escribe solo si Redis contestó: con Redis caído, no hay nada que intentar.'),
                                        ('return {"movieId"', 'La lista entera está en Redis; se corta en k al responder.')])]))
add(pydef('<code>Annotated[Datos, Depends(datos)]</code> le dice a FastAPI que el parámetro <code>d</code> sale de llamar a <code>datos()</code>. Las pruebas reemplazan esa función con <code>app.dependency_overrides</code> y no tocan el disco. Está explicado en <a href="ml01-linea-base.html#ae-fastapi">ML01</a>.'))
add(predict('ml02-p-api'))
add(try_('''docker compose up -d --wait
uv run reco servir
# en otra terminal:
curl -s "http://127.0.0.1:8000/v1/items/1/comprados-juntos?k=3"
curl -s "http://127.0.0.1:8000/v1/items/1/comprados-juntos?k=3"''', 'La primera respuesta dice <code>"fuente":"memoria"</code>: la clave no estaba y la API la escribió. La segunda, <code>"fuente":"redis"</code>. Las dos traen las mismas tres vecinas que <code>reco comprados 1 --k 3</code>. Anota los dos <code>ms</code>.'))
add(errs([('{"detail":"falta datos/vecinas/por-usuario/coseno-s3.parquet: corre uv run reco vecinos"}', 'corre <code>uv run reco vecinos --medida coseno</code>.'),
          ('ERROR:    [Errno 10048] error while attempting to bind on address (\'127.0.0.1\', 8000)', 'otro proceso usa el 8000; usa <code>uv run reco servir --puerto 8001</code>.')]))

# ---------- paso 6
add(step('paso-publicar', 'Paso 6. Publicar en Redis',
         step_map('publicar redis', 'La tabla de la API y un Redis vacío.', 'Una clave por película con vecinas, y cuánta memoria ocupan.',
                  'La primera request de cada película ya no pasa por memoria.', '<a href="#ae-publicar">Publicar antes</a>', 'unos 20 min'), ''))
add(W('python', 'reco/publicar.py', 'Sube a Redis la lista de cada película, en lotes de 500.', '<code>reco publicar</code>.', 'La misma tabla que lee la API.',
      'Una clave por película con vecinas, y la memoria que sumaron.', 'publicar redis',
      ['Cargar los datos y la conexión de la API.', 'Anotar la memoria de Redis.', 'Mandar un <code>SET</code> por película en un pipeline, de a 500.', 'Imprimir cuántas películas y cuánta memoria.'],
      [('"""', [('from reco import api', 'Reusa <code>Datos</code> y <code>Cache</code>: la clave que publica es la misma que lee la API.')]),
       ('def publicar', [('antes = c.r.info', '<code>INFO memory</code> devuelve, entre otras cosas, los bytes que usa Redis.'),
                         ('tubo = c.r.pipeline', 'Un pipeline junta los comandos y los manda juntos: unas 20 idas y vueltas en lugar de miles. Sin transacción, porque cada <code>SET</code> vale solo.'),
                         ('if n % lote == 0', 'Cada 500 se mandan, para no juntar todo en memoria.'),
                         ('except redis.RedisError', 'Si Redis no está, el comando termina con el arreglo en el mensaje.'),
                         ('print(f"versión', 'La versión publicada y la memoria que sumó.')])]))
add(try_('''uv run reco publicar
docker compose exec redis redis-cli dbsize''', '<code>versión coseno-s3-…: … películas publicadas</code> y <code>memoria de Redis: +… MB</code>. <code>dbsize</code> da ese número de películas, más las claves que haya escrito la API en el paso 5 (con la misma versión, son las mismas claves) y la de <code>salud</code> si existiera. Anota la memoria: la usas en <a href="#limitaciones-costo">Costo</a>.'))
add(errs([('Redis no contesta (Error 10061 connecting to 127.0.0.1:56380. ...): docker compose up -d --wait', 'Redis no está arriba; el mensaje trae el comando.'),
          ("OOM command not allowed when used memory > 'maxmemory'.", 'las listas no caben en 128 MB. Sube <code>--maxmemory</code> en <code>compose.yaml</code> o baja <code>VECINOS</code>.')]))
add(done(['La API responde desde Redis o desde memoria.', 'Todas las listas están en Redis antes de la primera request.', 'Redis puede caerse sin que la API deje de responder.'],
         'curl -s "http://127.0.0.1:8000/v1/items/260/comprados-juntos?k=2"', 'Con el servidor arriba: <code>"fuente":"redis"</code> desde la primera vez, porque <code>publicar</code> ya escribió la clave.'))
