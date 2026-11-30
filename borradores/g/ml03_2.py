# ML03, parte 2: endpoints, dependencias, infraestructura y el paso a paso en tres hitos.


def W(lang, path, que, quien, entra, sale, where, pseudo, plan):
    return Walk(lang, path, que, quien, entra, sale, where, pseudo).from_file(rd(path), plan).html()


# ---------------------------------------------------------------- endpoints
add('<h2 id="endpoints">Los endpoints</h2>\n')
add('<p>Como en ML01 y ML02, hay comandos y una API. Primero los comandos; todos los que reciben <code>--modo</code> usan <code>por-usuario</code> si no dices otra cosa, porque los modelos se miden con la partición por usuario:</p>\n')
add(table(['Comando', 'Qué hace'], [
    ['<code>uv run reco descargar</code>, <code>convertir</code>, <code>partir</code>, <code>matriz</code> y <code>azar</code>', 'Los del laboratorio de ML00, sin cambios.'],
    ['<code>uv run reco entrenar</code>', 'Entrena con el entrenamiento completo y guarda los factores en <code>datos/modelos/&lt;modo&gt;/&lt;modelo&gt;.npz</code>. Opción: <code>--modelo</code> (<code>als</code>, <code>bpr</code> o <code>todos</code>, por defecto).'],
    ['<code>uv run reco buscar</code>', 'Prueba la rejilla de perillas de un modelo en la validación y guarda la mejor en <code>datos/modelos/elegidos-&lt;modo&gt;.json</code>. Opción: <code>--modelo</code> (<code>als</code> por defecto).'],
    ['<code>uv run reco para-ti 1</code>', 'Imprime la lista del usuario 1 con su puntaje. Opciones: <code>--modelo</code>, <code>--k</code> y <code>--diversidad</code> (0 por defecto).'],
    ['<code>uv run reco explicar 1 3114</code>', 'Parte el puntaje de ALS del usuario 1 para la película 3114 en lo que aporta cada película que le gustó. Opción: <code>--n</code>, cuántos aportes mostrar.'],
    ['<code>uv run reco informe</code>', 'Mide el azar, el conteo de ML01, ALS, BPR y ALS con diversidad, con intervalos. Opciones: <code>--k</code> y <code>--diversidad</code> (0.3 por defecto).'],
    ['<code>uv run reco servir</code>', 'Levanta la API en <code>127.0.0.1</code>, en el puerto 8000 o el de <code>--puerto</code>.'],
    ['<code>uv run python fallas.py sobreajuste</code>, <code>prueba</code> o <code>nuevas</code>', 'Provoca una de las tres fallas de datos.'],
    ['<code>uv run pytest</code>', 'Las 30 pruebas, sin red y sin los datos.'],
]))
add(f'<p>Y la API {REF}, con dos rutas. La primera es un <code>GET</code> porque pedir una lista no cambia nada (<a href="../modules/m02-apis.html#metodos">M02</a>), y la persona va en la ruta porque es el recurso. La segunda es un <code>POST</code> aunque tampoco cambia nada: recibe una lista de hasta 500 películas, que no cabe cómoda en una URL.</p>\n')
add('''<div class="endpoint">
  <div class="ep-head"><span class="ep-method" data-m="GET">GET</span><code class="ep-path">/v1/usuarios/{user_id}/para-ti</code></div>
  <p class="ep-desc">La lista de una persona que estaba en el entrenamiento, con el modelo de <code>RECO_MODELO</code> (ALS por defecto). Dos parámetros opcionales: <code>k</code>, de 1 a 50, por defecto 10, y <code>diversidad</code>, el peso de MMR, de 0 a 1, por defecto 0.</p>
  <div class="ep-body">
    <p class="ep-sec">Request</p>
<pre data-lang="http"><code>GET /v1/usuarios/1/para-ti?k=2 HTTP/1.1
Host: 127.0.0.1:8000</code></pre>
    <p class="ep-sec">Respuesta 200, con los datos de juguete de <code>tests/test_api.py</code></p>
<pre data-lang="json"><code>{
  "fuente": "modelo",
  "modelo": "als",
  "version": "prueba",
  "k": 2,
  "diversidad": 0.0,
  "userId": 1,
  "ms": …,
  "items": [
    {"movieId": 20, "titulo": "B", "puntaje": 0.9},
    {"movieId": 40, "titulo": "D", "puntaje": 0.5}
  ]
}</code></pre>
    <p class="ep-sec">Códigos de respuesta</p>
    <ul class="ep-responses">
      <li><span class="st st--2xx">200</span><span>La lista. <code>fuente</code> dice si salió del modelo (<code>modelo</code>) o de lo popular (<code>popular</code>), cuando la persona no tiene vector; en ese caso <code>puntaje</code> es <code>null</code>. <code>version</code> es el modelo y la hora de su archivo.</span></li>
      <li><span class="st st--4xx">422</span><span>Un <code>k</code> fuera de 1 a 50, una <code>diversidad</code> fuera de 0 a 1 o un <code>user_id</code> que no es un número. Lo responde FastAPI antes de llamar a la función.</span></li>
      <li><span class="st st--5xx">503</span><span>Falta el archivo de factores: <code>{"detail": "falta datos/modelos/por-usuario/als.npz: corre uv run reco entrenar"}</code>.</span></li>
    </ul>
  </div>
</div>
<div class="endpoint">
  <div class="ep-head"><span class="ep-method" data-m="POST">POST</span><code class="ep-path">/v1/para-ti</code></div>
  <p class="ep-desc">La lista de alguien que no estaba en el entrenamiento, a partir de las películas que trae, con el fold-in de ALS. No guarda nada.</p>
  <div class="ep-body">
    <p class="ep-sec">Request</p>
<pre data-lang="http"><code>POST /v1/para-ti HTTP/1.1
Host: 127.0.0.1:8000
Content-Type: application/json

{"vistos": [10, 999], "k": 2}</code></pre>
    <p class="ep-sec">Respuesta 200, con los mismos datos de juguete</p>
<pre data-lang="json"><code>{
  "fuente": "fold-in",
  "modelo": "als",
  "version": "prueba",
  "k": 2,
  "diversidad": 0.0,
  "ignoradas": [999],
  "ms": …,
  "items": [
    {"movieId": 20, "titulo": "B", "puntaje": 0.5691},
    {"movieId": 40, "titulo": "D", "puntaje": 0.2439}
  ]
}</code></pre>
    <p class="ep-sec">Códigos de respuesta</p>
    <ul class="ep-responses">
      <li><span class="st st--2xx">200</span><span>La lista. <code>ignoradas</code> son las películas que no tienen fila en V. Si ninguna la tiene, <code>fuente</code> es <code>popular</code>.</span></li>
      <li><span class="st st--4xx">409</span><span>La API sirve BPR (<code>RECO_MODELO=bpr</code>): <code>{"detail": "el fold-in necesita ALS: BPR no tiene una fórmula cerrada"}</code>.</span></li>
      <li><span class="st st--4xx">422</span><span>Más de 500 películas, <code>k</code> o <code>diversidad</code> fuera de rango, o un cuerpo que no es JSON.</span></li>
      <li><span class="st st--5xx">503</span><span>Falta el archivo de factores, como arriba.</span></li>
    </ul>
  </div>
</div>
<div class="endpoint">
  <div class="ep-head"><span class="ep-method" data-m="GET">GET</span><code class="ep-path">/salud</code></div>
  <p class="ep-desc">Si la API está viva y qué modelo carga. La primera vez carga los factores.</p>
  <div class="ep-body">
    <p class="ep-sec">Respuesta 200</p>
<pre data-lang="json"><code>{"api": "ok", "modelo": "als", "version": "als-…"}</code></pre>
    <p class="ep-sec">Códigos de respuesta</p>
    <ul class="ep-responses">
      <li><span class="st st--2xx">200</span><span>La API y el modelo están listos.</span></li>
      <li><span class="st st--5xx">503</span><span>Falta el archivo de factores.</span></li>
    </ul>
  </div>
</div>
''')
add('<p>El valor de <code>ms</code> depende de tu máquina, y por eso no se muestra: lo mides en el <a href="#paso-api">paso 6</a>. Los puntajes del <code>POST</code> salen de la cuenta de la <a href="#ae-foldin">figura ML03.8</a>, redondeados a cuatro decimales.</p>\n')

# ---------------------------------------------------------------- dependencias
add('<h2 id="dependencias">Dependencias</h2>\n')
add(table(['Dependencia', 'Para qué'], [
    ['<code>numpy</code> 2.5.5', 'Los factores, el producto <code>V @ u</code> y los sistemas de ecuaciones.'],
    ['<code>pandas</code> 3.1.1', 'La partición, el informe y la búsqueda como tablas.'],
    ['<code>pyarrow</code> 26.0.1', 'Leer y escribir Parquet.'],
    ['<code>scipy</code> 1.18.1', 'La matriz dispersa de positivos.'],
    ['<code>implicit</code> 0.7.3', 'ALS y BPR para feedback implícito, con el código pesado en C++.'],
    ['<code>threadpoolctl</code> 3.8.0', 'Limitar a un hilo la librería de álgebra mientras entrena <code>implicit</code>, que ya usa sus propios hilos.'],
    ['<code>fastapi</code> 0.165.0', 'La API: rutas, validación y dependencias.'],
    ['<code>uvicorn</code> 0.54.0', 'El servidor HTTP que corre la app.'],
    ['<code>pytest</code> 9.2.0, <code>hypothesis</code> 6.170.17 y <code>httpx</code> 0.29.0 (grupo <code>dev</code>)', 'Las pruebas; <code>httpx</code> lo usa el <code>TestClient</code>.'],
]))
add(f'<p>Las versiones se verificaron en PyPI el 26 de noviembre de 2026; <code>implicit</code> 0.7.3 se leyó en su código fuente para escribir esta guía {DOC}. Comparado con ML02, sale <code>redis</code> y entran <code>implicit</code> y <code>threadpoolctl</code>.</p>\n')
add(W('toml', 'pyproject.toml', 'Declara el proyecto, sus dependencias exactas y el comando <code>reco</code>.', '<code>uv sync</code> y <code>uv run</code>.',
      'Nada: lo escribes una vez.', 'Un entorno con Python 3.13 y once paquetes, y el comando <code>reco</code>.', 'terminal cli',
      ['Nombrar el proyecto y pedir Python 3.13 o más nuevo.', 'Listar las dependencias del laboratorio, los modelos y la API, cada una con su versión exacta.',
       'Separar las de prueba en el grupo <code>dev</code>.', 'Crear el comando <code>reco</code> y decir dónde están el paquete y las pruebas, como en ML00.'],
      [('[project]', [('"numpy==', 'numpy, pandas, pyarrow y scipy: las del laboratorio.'),
                      ('"implicit==', 'ALS y BPR. La versión importa más que en las otras: el sentido de <code>alpha</code> y la forma de los vectores de BPR cambiaron entre versiones.'),
                      ('"threadpoolctl==', 'La usa <code>factores.entrenar</code>; sin ella, <code>implicit</code> avisa que OpenBLAS usa varios hilos y entrena más lento.'),
                      ('"fastapi==', 'La API y el servidor que la corre.'),
                      ('dev = ', 'Las pruebas, separadas: <code>uv sync</code> las instala, pero no van a producción.')],
        '<p>Lo de abajo es igual que en <a href="ml00-laboratorio.html#dependencias">ML00</a>: el comando <code>reco</code>, el empaquetado con hatchling y dónde busca pytest.</p>\n'),
       ('[project.scripts]', [])]))
add(try_('uv sync', 'uv crea <code>.venv</code>, instala Python 3.13 si no lo tienes y termina con una lista de paquetes instalados, entre ellos <code>implicit==0.7.3</code>. Si dice <code>No solution found</code>, revisa que copiaste las versiones tal cual; si intenta compilar <code>implicit</code>, mira el aviso de <a href="#ae-instalar">Antes de empezar</a>.'))

# ---------------------------------------------------------------- infraestructura
add('<h2 id="infraestructura">La infraestructura</h2>\n')
add('<p>Un proyecto de Python y una carpeta de datos, sin contenedores. Así queda cuando termines:</p>\n')
add(code('bash', '''ml03-para-ti/
├── .python-version, .gitignore, pyproject.toml
├── fallas.py             las fallas: sobreajuste, prueba y nuevas
├── reco/
│   ├── __init__.py
│   ├── config.py         rutas, constantes y las perillas de los modelos
│   ├── cli.py            los once comandos
│   ├── descargar.py, convertir.py, partir.py, matriz.py,
│   │   metricas.py, evaluar.py, azar.py     el laboratorio de ML00
│   ├── popular.py        el conteo de ML01, para comparar y rellenar
│   ├── bootstrap.py      los intervalos de ML01
│   ├── factores.py       entrenar ALS y BPR, y recomendar con sus vectores
│   ├── diversidad.py     MMR y la diversidad de géneros
│   ├── busqueda.py       la rejilla, medida en la validación
│   ├── informe.py        la tabla contra el conteo
│   ├── explicar.py       los aportes y el fold-in
│   └── api.py            GET /v1/usuarios/{id}/para-ti y POST /v1/para-ti
├── tests/
│   ├── test_metricas.py, test_partir.py, test_evaluar.py   de ML00
│   ├── test_bootstrap.py                                   de ML01
│   ├── test_factores.py
│   ├── test_explicar.py
│   ├── test_diversidad.py
│   └── test_api.py
└── datos/                la crean los comandos; no va al repositorio
    ├── crudo/, parquet/, particion/, matriz/    como en ML00
    ├── modelos/          un .npz por modo y modelo, y elegidos-<modo>.json
    └── informe/          un CSV por corrida'''))
add(f'<p><code>.python-version</code> y <code>.gitignore</code> son los de <a href="{ML0}#infraestructura">ML00</a>, sin cambios:</p>\n')
add(code('bash', '3.13', '.python-version'))
add(code('bash', rd('.gitignore').strip('\n'), '.gitignore'))
add(whole('python', 'reco/__init__.py', rd('reco/__init__.py'), 'Convierte la carpeta <code>reco</code> en un paquete.',
          'Python, hatchling y todos los demás archivos.', 'Nada.', 'Un paquete con una línea de descripción.', 'cli'))

# ---------------------------------------------------------------- paso a paso
add('<h2 id="paso-a-paso">Paso a paso</h2>\n')
add(hito(1, 3, 70, 'Un vector por persona', 'El laboratorio, ALS y BPR entrenados con las perillas por defecto. Al final, <code>reco para-ti 1</code> te dice qué le recomendaría cada modelo al usuario 1.',
         [('paso-laboratorio', 'El laboratorio, como caja negra'), ('paso-entrenar', 'Entrenar ALS y BPR')]))

# ---------- paso 1
add(step('paso-laboratorio', 'Paso 1. El laboratorio de ML00 y ML01, como caja negra',
         step_map('laboratorio cli config crudo parquet particion', 'Un proyecto vacío, ya instalado.',
                  'Los datos descargados y partidos; <code>reco --help</code> con once comandos.',
                  'Desde aquí, todo se mide igual que en ML00, ML01 y ML02.', '<a href="#ae-repaso">Lo que viene de las guías anteriores</a>', 'unos 25 min'), ''))
add(f'<p>Esta guía mide con el laboratorio de ML00 y compara con el conteo de ML01. Si hiciste esas guías, o ML02, copia sus archivos a este proyecto; si no, están completos en el <a href="#anexo-laboratorio">anexo</a>. No hace falta leerlos: esta guía solo usa lo que sale de la caja.</p>\n')


def caja():
    f = 'fml03n'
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
    for k, (a, s) in enumerate([('partir.cargar', 'train y test'), ('partir.por_usuario', 'la validación'),
                                ('matriz.construir', 'M, usuarios, ítems'), ('evaluar.por_usuario', 'una fila por usuario'),
                                ('popular.recomendador', 'el relleno'), ('bootstrap.diferencia', 'contra el conteo')]):
        y = 18 + k * 39
        b.append(f'<rect class="dg-box" x="576" y="{y}" width="184" height="33" rx="6"/>')
        b.append(text(584, y + 14, a, 'dg-tiny dg-mono'))
        b.append(text(584, y + 28, s, 'dg-tiny'))
    return svg(f, 770, 268, 'El laboratorio como caja negra',
               'A la izquierda, GroupLens. En el centro, ocho módulos: descargar, convertir, partir, matriz, metricas y evaluar, azar, popular y bootstrap. '
               'A la derecha, las seis funciones que usa esta guía: partir.cargar, partir.por_usuario, matriz.construir, evaluar.por_usuario, popular.recomendador y bootstrap.diferencia.', '\n'.join(b))


add(figure(caja(), '<b>Figura ML03.L.</b> Lo que entra, los módulos y las seis funciones que esta guía llama. <code>partir.por_usuario</code> se usa dos veces: para la prueba, en ML00, y para la validación, en el paso 3.'))
add(table(['Archivo', 'Qué usa esta guía de él', 'En el anexo'], [
    ['<code>reco/descargar.py</code>, <code>convertir.py</code>', '<code>reco descargar</code> y <code>convertir</code>', '<a href="#anexo-datos">Los datos</a>'],
    ['<code>reco/partir.py</code>, <code>matriz.py</code>', '<code>partir.cargar(modo)</code>, <code>partir.por_usuario</code> y <code>matriz.construir(train)</code>', '<a href="#anexo-particion">La partición y la matriz</a>'],
    ['<code>reco/metricas.py</code>, <code>evaluar.py</code>, <code>azar.py</code>, <code>bootstrap.py</code>', 'Medir una lista por usuario, el piso y los intervalos', '<a href="#anexo-medir">Medir</a>'],
    ['<code>tests/test_metricas.py</code>, <code>test_partir.py</code>, <code>test_evaluar.py</code>, <code>test_bootstrap.py</code>', 'Dieciséis pruebas que siguen valiendo', '<a href="#anexo-pruebas">Las pruebas</a>'],
]))
add('<p>Tres archivos cambian, y van completos aquí: <code>popular.py</code> (solo el conteo de ML01, el mismo de ML02), <code>config.py</code> y <code>cli.py</code>.</p>\n')
add(whole('python', 'reco/popular.py', rd('reco/popular.py'), 'El conteo de ML01: cuántos positivos tiene cada película, y un recomendador que devuelve las más contadas que no viste.',
          '<code>informe.py</code> (la fila de referencia), <code>busqueda.py</code> y la API (el relleno).', 'El entrenamiento.', 'Una serie ordenada y una función con la firma del evaluador.', 'laboratorio'))
add(f'<p>Es el <a href="{ML1}#paso-popular">paso 2 de ML01</a> sin el decaimiento, la bayesiana ni el género: el conteo fue la vara, y es la única que esta guía necesita. El desempate por <code>movieId</code> hace que dos corridas den la misma lista.</p>\n')
add(W('python', 'reco/config.py', 'Junta las rutas, las constantes y las perillas de los dos modelos.', 'Todos los módulos.',
      'Variables de entorno opcionales: <code>RECO_DATOS</code>, <code>RECO_UMBRAL</code>, <code>RECO_DIVERSIDAD</code> y <code>RECO_MODELO</code>.',
      'Constantes.', 'config',
      ['Decir dónde viven los datos y sus carpetas, con dos nuevas: modelos e informe.', 'Copiar las constantes del laboratorio: la descarga, el positivo, la fracción de prueba, k y los remuestreos.',
       'Sumar las de esta guía: la fracción de validación, las perillas por defecto de ALS y BPR, la rejilla de cada uno, los candidatos de MMR, su peso y el modelo de la API.'],
      [('"""', [('DATOS = Path', 'La raíz de los datos, que se puede mover con <code>RECO_DATOS</code>; las pruebas no la usan.'),
                ('MODELOS = DATOS', '<code>modelos/</code> e <code>informe/</code> son de esta guía; las demás, del laboratorio.'),
                ('URL_ZIP', 'La descarga de ML00, con su MD5 para comprobar que el zip llegó entero.')]),
       ('UMBRAL_POSITIVO', [('UMBRAL_POSITIVO', 'El positivo (4.0 o más), la fracción de prueba, k y los mil remuestreos de ML01.'),
                            ('FRACCION_VALIDACION', 'La validación: el último 10&#8239;% del entrenamiento de cada persona, como en la <a href="#ae-validacion">figura ML03.10</a>.'),
                            ('ALS = {', 'Las perillas de ALS si no corriste <code>reco buscar</code>: 64 factores, λ = 0.1, α = 10 y 15 vueltas.'),
                            ('BPR = {', 'Las de BPR: 64 factores, tasa 0.01, λ = 0.01 y 100 pasadas.'),
                            ('REJILLA = {', 'Lo que prueba <code>reco buscar</code>: 4 × 3 × 3 = 36 combinaciones de ALS y 3 × 2 × 2 = 12 de BPR. Las vueltas no se buscan.'),
                            ('CANDIDATOS', 'MMR reordena los 100 mejores, no todo el catálogo.'),
                            ('DIVERSIDAD', 'El peso de MMR del informe; la API y <code>para-ti</code> usan 0 si no se lo pides.'),
                            ('MODELO_API', 'El modelo que sirve la API. Se elige con el informe, no con el gusto.')])]))
add(W('python', 'reco/cli.py', 'Define los once comandos <code>reco</code> y le pasa a cada uno sus opciones.', 'Tu terminal, con <code>uv run reco …</code>.',
      'Los argumentos de la línea de comandos.', 'Lo que imprima cada comando.', 'cli terminal',
      ['Escribir una función corta por comando que importa su módulo y lo llama.', 'Armar el analizador con un subcomando por función.',
       'Darles <code>--modo</code> a los que leen la partición, con <code>por-usuario</code> por defecto.', 'Leer los argumentos y llamar a la función del comando.'],
      [('"""', [('MODOS =', 'Las dos particiones de ML00.'), ('def _descargar', 'Cada comando importa su módulo adentro: <code>reco --help</code> arranca sin cargar pandas ni <code>implicit</code>.')]),
       ('def _matriz', [('def _matriz', '<code>matriz</code> y <code>azar</code> son del laboratorio.'), ('def _entrenar', 'Entrenar y guardar.'),
                        ('for nombre in factores.MODELOS', 'Con <code>--modelo todos</code>, ALS y después BPR.'), ('def _buscar', 'La rejilla de un modelo.')]),
       ('def _para_ti', [('def _para_ti', 'La lista de un usuario, impresa con títulos.'), ('def _explicar', 'Los aportes de un puntaje.')]),
       ('def _informe', [('def _informe', 'El informe, con las opciones tal cual.'), ('uvicorn.run', 'La API escucha solo en <code>127.0.0.1</code>.'),
                         ('def _modo', '<code>por-usuario</code> por defecto: es la partición en la que cada usuario tiene pasado y futuro.')]),
       ('def main', [('sub.add_parser("descargar"', 'Dos comandos sin opciones.'), ('for nombre, f, ayuda', 'Tres comandos del laboratorio con <code>--modo</code>.'),
                     ('sub.add_parser("entrenar"', '<code>reco entrenar</code> entrena los dos si no dices cuál.'),
                     ('sub.add_parser("buscar"', 'La búsqueda va de a un modelo: ALS tarda más por tener más combinaciones.')]),
       ('s = sub.add_parser("para-ti"', [('sub.add_parser("para-ti"', 'El usuario va como argumento posicional: <code>reco para-ti 1</code>.'),
                                        ('"--diversidad", type=float, default=0.0', 'Sin diversidad por defecto: la lista tal como la ordena el modelo.'),
                                        ('sub.add_parser("explicar"', 'Dos posicionales: el usuario y la película.')]),
       ('s = sub.add_parser("informe"', [('sub.add_parser("informe"', 'El informe sí usa diversidad por defecto, para la fila <code>als-diverso</code>.'),
                                        ('sub.add_parser("servir"', 'Servir no recibe <code>--modo</code>: la API usa siempre la partición por usuario.'),
                                        ('a = p.parse_args', 'argparse valida las opciones y llama a la función del comando.')])]))
add(predict('ml03-p-laboratorio'))
add(try_('''uv run reco --help
uv run reco descargar
uv run reco convertir
uv run reco partir''', 'La ayuda lista los once comandos entre llaves. <code>descargar</code> imprime <code>datos en datos/crudo/ml-latest-small</code>; <code>partir</code>, sin <code>--modo</code>, escribe <code>datos/particion/por-usuario/</code>. Las salidas de cada comando están explicadas en el <a href="#anexo-laboratorio">anexo</a> y en ML00.'))
add(errs([('ModuleNotFoundError: No module named \'reco.descargar\'', 'falta copiar un archivo del laboratorio. La tabla de arriba dice cuáles son.'),
          ('FileNotFoundError: datos/particion/por-usuario/train.parquet', 'corre <code>uv run reco partir</code>; los demás comandos leen la partición.')]))

# ---------- paso 2
add(step('paso-entrenar', 'Paso 2. Entrenar ALS y BPR',
         step_map('factores particion dmodelos', 'La partición por usuario.', 'Dos archivos en <code>datos/modelos/por-usuario/</code>: <code>als.npz</code> y <code>bpr.npz</code>.',
                  'Hasta aquí, una persona era una fila de unos; ahora es un vector de 64 números.', '<a href="#ae-factores">Los factores</a>, <a href="#ae-confianza">la confianza</a> y <a href="#ae-als">ALS</a>', 'unos 45 min'), ''))
add('<p>Un archivo entrena, guarda, carga y recomienda. Es el archivo central de la guía, y por eso va con más detalle. Usa <code>implicit</code> solo para entrenar: los puntajes y la lista los calcula con numpy, para que el informe, la API y las pruebas compartan la misma cuenta.</p>\n')
add(W('python', 'reco/factores.py', 'Entrena ALS o BPR, guarda y carga sus factores, y arma un recomendador con ellos.',
      '<code>reco entrenar</code> y <code>para-ti</code>, <code>busqueda.py</code>, <code>informe.py</code>, <code>explicar.py</code> y la API.',
      'La matriz de positivos y las perillas de un modelo.', 'U y V con los ids de cada fila, en memoria o en un <code>.npz</code>.', 'factores dmodelos',
      ['Para ALS, convertir los positivos en confianza; para BPR, pasarlos tal cual.', 'Entrenar con un solo hilo de álgebra y medir cuánto tarda; dejar en cero el vector de quien no tiene positivos.',
       'Guardar U y V junto con el id de MovieLens de cada fila.', 'Para recomendar: multiplicar V por el vector de la persona, sacar lo visto y quedarse con los k mejores, o con MMR si hay peso.',
       'Si la persona no tiene vector, o la lista queda corta, completar con el conteo.'],
      [('"""', [('from implicit.cpu.als', 'Las clases de CPU, importadas directo: <code>implicit</code> no intenta buscar una GPU.'),
                ('from threadpoolctl', 'Para limitar los hilos de BLAS, la librería de álgebra que usa numpy.'),
                ('MODELOS = (', 'Los dos modelos de la guía.'),
                ('def confianza', 'Copia la matriz como <code>csr_matrix</code> de float32: es el tipo que espera <code>implicit</code>, que no acepta los <code>csr_array</code> nuevos de scipy en todas sus funciones.'),
                ('c.data = 1.0', '<code>data</code> son solo las celdas guardadas, los positivos: 1 + α · 1. Los huecos no se tocan.')]),
       ('def entrenar', [('with threadpool_limits', 'Un hilo de BLAS mientras dura el bloque. <code>implicit</code> paraleliza solo, y dos niveles de hilos se pisan.'),
                         ('alpha=1.0', '<code>alpha</code> de <code>implicit</code> en 1: la confianza ya viene armada.'),
                         ('datos = confianza', 'ALS recibe la confianza; BPR, los positivos.')]),
       ('elif nombre == "bpr"', [('elif nombre == "bpr"', 'BPR con su tasa, su λ y sus pasadas.'),
                         ('modelo.fit', 'El entrenamiento. Solo se mide esta línea.'),
                         ('U[np.diff(datos.indptr)', '<code>indptr</code> marca dónde empieza cada fila; una diferencia de cero es una persona sin positivos. Su vector queda en cero, y <code>puntajes</code> la trata como desconocida.')]),
       ('class Factores', [('self.fila =', 'Del id de MovieLens a la fila de U, en un diccionario.'),
                           ('def indices', 'De ids de películas a columnas de V, con búsqueda binaria sobre los ids ordenados.'),
                           ('pos = np.clip', 'Un id que no está cae en cualquier posición; la comparación de la línea siguiente lo descarta.'),
                           ('def puntajes', 'El producto <code>V @ u</code>: un puntaje por película, de una vez.')]),
       ('def top_k', [('p[np.asarray(excluir', 'Lo visto vale menos infinito y nunca sale.'),
                      ('k = min(k', 'Si quedan menos películas que k, devuelve las que hay.'),
                      ('np.lexsort', 'Ordena por puntaje de mayor a menor y, para empatar, por posición: dos corridas dan la misma lista.'),
                      ('def elegir', 'Sin peso, el top k. Con peso, MMR.'),
                      ('cand = top_k', 'MMR solo mira las 100 mejores: comparar todo el catálogo entre sí sería demasiado.')]),
       ('def recomendador', [('if p is None', 'Sin vector, el conteo de ML01.'),
                             ('if len(lista) < k', 'Si sacar lo visto dejó menos de k, completa con el conteo sin repetir.'),
                             ('def elegidos', 'Las perillas por defecto, pisadas por las que eligió <code>reco buscar</code>.'),
                             ('base |= json', '<code>|=</code> mezcla dos diccionarios: las claves del archivo ganan.')]),
       ('def ruta', [('def ruta', 'Un archivo por modo y modelo.'),
                     ('np.savez', 'Un solo archivo con U, V, los ids, las perillas como JSON y el nombre: lo que hace falta para cargarlo sin el entrenamiento.'),
                     ('print(f"U {U.shape[0]}', 'Dos números para anotar: el tamaño de U y V, y lo que ocupan.'),
                     ('def cargar', 'Lo inverso de guardar.')]),
       ('def mostrar', [('raise SystemExit', 'Un usuario sin vector termina con un mensaje, no con una lista inventada.'),
                        ('for i in elegir', 'Puntaje, id y título de cada película.')])]))
add(pydef('<code>np.lexsort((a, b))</code> ordena por la <em>última</em> clave, <code>b</code>, y desempata con la anterior: por eso <code>-p</code> va al final. <code>arreglo[mascara]</code> se queda con los elementos donde la máscara es verdadera. <code>dict | dict</code> une dos diccionarios, y el de la derecha gana en las claves repetidas.'))
add(predict('ml03-p-topk'))
add(try_('''uv run reco matriz
uv run reco entrenar
uv run reco para-ti 1
uv run reco para-ti 1 --modelo bpr''', 'Por cada modelo, cuatro líneas: sus perillas en JSON, <code>U 610 × 64, V … × 64: … MB</code> (en BPR, <code>× 65</code>), los segundos de entrenamiento y la ruta del <code>.npz</code>. Anota los segundos y los MB de los dos. <code>para-ti 1</code> imprime <code>usuario 1, als, diversidad 0.0: … películas en el entrenamiento</code> y diez líneas con puntaje, id y título.'))
add(callout('def', 'Lee la salida', '<p>Mira las dos listas del usuario 1 y compáralas con lo que vio: <code>uv run python -c "import pandas as pd; t = pd.read_parquet(\'datos/particion/por-usuario/train.parquet\'); print(t[(t.userId == 1) &amp; (t.rating &gt;= 4)].movieId.head(20).tolist())"</code>. Los puntajes de ALS y BPR no se comparan entre sí: están en escalas distintas. Lo que se compara es el orden, y eso lo hace el informe.</p>'))
add(errs([('ValueError: modelo desconocido: svd', 'el nombre no es <code>als</code> ni <code>bpr</code>. <code>--modelo</code> solo acepta esos.'),
          ('el usuario 99999 no tiene vector: no estaba en el entrenamiento o no tiene positivos', 'ese usuario no existe en MovieLens small, o no calificó nada con 4.0 o más antes de su prueba.')]))
add(done(['El laboratorio descarga, convierte y parte.', 'ALS y BPR entrenan con las perillas por defecto y guardan sus factores.', '<code>reco para-ti</code> muestra la lista de cualquier usuario con los dos modelos.'],
         'uv run reco para-ti 414 --k 5', '<code>usuario 414, als, diversidad 0.0: …</code> y cinco líneas. El 414 es el usuario con más calificaciones de MovieLens small: su lista no tiene casi nada popular, porque ya lo vio.'))

# ---------- hito 2
add(hito(2, 3, 90, 'Medir contra la línea base', 'Las perillas elegidas en la validación, y el informe que dice si los vectores le ganan al conteo, con intervalos y con diversidad.',
         [('paso-buscar', 'La rejilla, sin mirar la prueba'), ('paso-informe', 'El informe y la diversidad')]))

# ---------- paso 3
add(step('paso-buscar', 'Paso 3. La rejilla, sin mirar la prueba',
         step_map('busqueda particion dinforme dmodelos', 'La partición por usuario.', 'Un CSV con 36 combinaciones de ALS (o 12 de BPR) y un JSON con la mejor.',
                  'Las perillas dejan de ser las de fábrica y pasan a ser las que eligió la validación.', '<a href="#ae-validacion">Las perillas</a>', 'unos 40 min'), ''))
add(W('python', 'reco/busqueda.py', 'Prueba cada combinación de perillas en una validación sacada del entrenamiento y guarda la mejor.',
      '<code>reco buscar</code> y <code>fallas.py</code>.', 'Un modo, un modelo y si se mide sobre la prueba (solo para la falla).',
      'Una tabla ordenada por NDCG, un CSV y <code>elegidos-&lt;modo&gt;.json</code>.', 'busqueda dinforme dmodelos',
      ['Partir el entrenamiento por tiempo: lo de adentro entrena, el último 10&#8239;% de cada persona valida.',
       'Para cada combinación de la rejilla: armar la matriz, entrenar, recomendar y medir NDCG y recall en la validación.',
       'Ordenar por NDCG y guardar la tabla.', 'Escribir las perillas ganadoras en el JSON que lee <code>factores.elegidos</code>.'],
      [('"""', [('def validacion', 'La misma función de ML00, aplicada al entrenamiento.'),
                ('interno, val, _', 'La prueba de verdad no aparece en esta función: no se puede usar por accidente.'),
                ('def combinaciones', 'Una combinación por cada producto de los valores de la rejilla.'),
                ('itertools.product', 'El producto cartesiano: 4 × 3 × 3 = 36 diccionarios para ALS.')]),
       ('def medir', [('U, V, segundos', 'Cada combinación entrena un modelo desde cero.'),
                      ('relleno =', 'El conteo se calcula con el entrenamiento que recibe, no con el completo.'),
                      ('return params |', 'Las perillas, con su NDCG, su recall y los segundos.')]),
       ('def buscar', [('a, b = (train, test) if sobre_prueba', 'Con <code>sobre_prueba</code> mide en la prueba: es la falla 2, y nada más lo usa.'),
                       ('sort_values', 'La mejor arriba.'),
                       ('if guardar', 'La falla 2 no guarda: no pisa el CSV ni el JSON de la búsqueda honesta.'),
                       ('todos[nombre] =', 'Solo las perillas de la rejilla. <code>.item()</code> convierte el número de numpy en uno de Python, que JSON sabe escribir.')])]))
add(pydef('<code>itertools.product(*rejilla.values())</code> recibe las tres tuplas de valores como argumentos separados (eso hace el <code>*</code>) y devuelve todas sus combinaciones. <code>dict(zip(rejilla, valores))</code> vuelve a ponerles nombre: <code>zip</code> junta cada clave con su valor.'))
add(why('Medir en una validación sacada del entrenamiento, con la misma partición por tiempo.', 'Buscar sobre la prueba, o con una validación al azar. La primera mide optimismo; la segunda deja que el modelo vea el futuro de cada persona.',
        'La validación es más chica que la prueba y su ganadora puede ser suerte: dos combinaciones con NDCG casi igual son un empate. Si el CSV muestra varias arriba con diferencias en el cuarto decimal, elige la más simple (menos factores).'))
add(predict('ml03-p-rejilla'))
add(try_('''uv run reco buscar --modelo als
uv run reco buscar --modelo bpr
uv run reco entrenar''', '<code>== als, modo por-usuario: NDCG@10 en validación, 36 combinaciones</code>, las diez mejores con sus perillas, NDCG, recall y segundos, y <code>elegidos para als: {…}</code>. Lo mismo para BPR con 12. Anota la mejor de cada uno. El último <code>entrenar</code> vuelve a entrenar con las perillas elegidas: comprueba que la primera línea de cada modelo las muestra.'))
add(callout('def', 'Lee la salida', '<p>Mira el CSV de ALS (<code>datos/informe/busqueda-als-por-usuario.csv</code>) por columnas. ¿Ganan los modelos con λ alto o bajo? ¿Con 16 factores o con 128? Si los mejores tienen 128 factores y λ = 1.0, el modelo usa la capacidad que le das porque la regularización lo frena; si tienen pocos factores, MovieLens small no alcanza para más. Es la misma pregunta que hace la falla 1.</p>'))
add(errs([('KeyError: \'tasa\'', 'un <code>elegidos-por-usuario.json</code> viejo, de otra versión de la guía. Bórralo y corre <code>reco buscar</code> otra vez.')]))

# ---------- paso 4
add(step('paso-informe', 'Paso 4. El informe y la diversidad',
         step_map('informe diversidad dinforme', 'La partición por usuario y las perillas elegidas.', 'Una tabla de cinco filas con intervalos y una columna de diversidad.',
                  'Aquí se decide si los vectores le ganan a lo popular, y cuánto cuesta la diversidad.', '<a href="#ae-diversidad">Diversidad</a>', 'unos 50 min'), ''))
add('<p>Primero, la diversidad: MMR para reordenar y la medida de géneros para el informe.</p>\n')
add(W('python', 'reco/diversidad.py', 'Reordena candidatas con MMR y mide qué tan distintos son los géneros de una lista.',
      '<code>factores.elegir</code> (MMR) e <code>informe.py</code> (la medida).', 'Candidatas con su relevancia y V; o una lista y los géneros.',
      'Las candidatas reordenadas; o un número de 0 a 1.', 'diversidad',
      ['Calcular el coseno entre los vectores de las candidatas.', 'Llevar la relevancia a la escala de 0 a 1.',
       'Elegir de a una la que tenga más relevancia menos parecido, y actualizar el parecido de las demás.',
       'Para medir una lista: promediar el Jaccard de géneros de cada par y restarlo de 1.'],
      [('"""', [('def similitudes', 'El coseno entre todas las candidatas, en una matriz de 100 × 100.'),
                ('X = X / np.where', 'Divide cada vector por su largo; un vector de ceros se deja como está, para no dividir por cero.')]),
       ('def mmr', [('rel = (rel - rel.min())', 'La relevancia, entre 0 y 1: así se puede restar con el parecido, que es un coseno. Si todas valen lo mismo, todas valen 1.'),
                    ('S = similitudes', 'El parecido de cada candidata con cada otra.'),
                    ('valor = np.where(libres', 'La fórmula de MMR; las ya elegidas valen menos infinito.'),
                    ('parecido = np.maximum', 'El parecido de cada candidata con lo elegido es el máximo: basta con parecerse mucho a una.')]),
       ('def de_generos', [('if not pares', 'Una lista de menos de dos películas no tiene pares: diversidad 0.'),
                           ('total += len(ga & gb)', 'El Jaccard del par. Dos películas sin géneros cuentan como iguales.'),
                           ('return 1 - total', 'Uno menos el promedio: 0 si todas tienen los mismos géneros.')])]))
add(predict('ml03-p-mmr'))
add(f'<p>Después, el informe. Es el de <a href="{ML1}#paso-informe">ML01</a> con otras filas: el azar, el conteo, ALS, BPR y ALS con diversidad. Entrena los dos modelos con las perillas elegidas, imprime cuánto tardó cada uno y cuánto ocupan sus factores, y suma la columna de diversidad.</p>\n')
add(W('python', 'reco/informe.py', 'Mide cinco recomendadores con el mismo evaluador y los compara con el conteo.', '<code>reco informe</code>.',
      'Un modo, k y el peso de la diversidad.', 'Una tabla impresa y un CSV en <code>datos/informe/</code>.', 'informe dinforme',
      ['Armar los cinco recomendadores: el azar, el conteo, ALS, BPR y ALS con MMR.', 'Medir cada uno usuario por usuario y comprobar que todos midieron a los mismos usuarios.',
       'Para cada uno: medias con intervalo, diferencia pareada contra el conteo, cobertura y diversidad media de géneros.', 'Imprimir la tabla y guardar el CSV.'],
      [('"""', [('def variantes', 'Los cinco recomendadores, en un diccionario.'),
                ('relleno = popular', 'El conteo es fila y relleno a la vez.'),
                ('params = factores.elegidos', 'Las perillas de <code>reco buscar</code>, si corrió; si no, las de <code>config.py</code>.'),
                ('print(f"{nombre}: {segundos', 'El costo de cada modelo: segundos de entrenamiento y MB de factores.'),
                ('out["als-diverso"]', 'El mismo ALS, con MMR: solo cambia el orden.')]),
       ('def tablas', [('usuarios = out["conteo"]', 'El orden de usuarios del conteo es la referencia.'),
                       ('assert (t["userId"]', 'La diferencia pareada compara usuario con usuario: si un recomendador midió a otros, el informe se detiene.')]),
       ('def resumir', [('dif, dlo, dhi', 'La diferencia pareada contra el conteo, con su intervalo, como en ML01.'),
                        ('div = np.mean', 'La diversidad de géneros, promediada sobre las listas de todos los usuarios.')]),
       ('def informe', [('generos = {', 'De cada película, su lista de géneros, de <code>peliculas.parquet</code>.'),
                        ('ruta = config.INFORME', 'Un CSV por modo, k y peso: correr con otro peso no pisa el anterior.')])]))
add(try_('uv run reco informe', 'Primero <code>als: … s de entrenamiento, … MB de factores</code> y lo mismo para BPR. Después <code>== modo por-usuario, k = 10, diversidad 0.3: …</code> y una tabla de cinco filas con <code>variante</code>, <code>usuarios</code>, <code>recall</code>, <code>ndcg</code>, <code>ndcg_vs_conteo</code>, <code>cobertura</code> y <code>diversidad</code>. La columna <code>usuarios</code> es la misma en las cinco. Se lee en <a href="#comprueba-informe">Cómo comprobar</a>.'))
add(errs([('AssertionError: bpr: otros usuarios', 'el evaluador devolvió otro orden de usuarios para un recomendador: revisa que <code>evaluar.py</code> sea el del anexo.')]))
add(done(['Las perillas de ALS y BPR salen de la validación, no de la prueba.', 'Un informe compara cinco recomendadores con intervalos y diversidad.', 'Sabes cuánto tarda y cuánto ocupa cada modelo.'],
         'uv run reco informe --diversidad 0.6', 'Otra tabla y otro CSV, <code>por-usuario-k10-d0.6.csv</code>. Compara la fila <code>als-diverso</code> con la de 0.3: más diversidad y, casi seguro, menos NDCG.'))

# ---------- hito 3
add(hito(3, 3, 70, 'Explicar y servir', 'El puntaje partido en aportes, el fold-in para alguien nuevo y la API que sirve las dos listas.',
         [('paso-explicar', 'Por qué esta película'), ('paso-api', 'La API')]))

# ---------- paso 5
add(step('paso-explicar', 'Paso 5. Por qué esta película',
         step_map('explicar dmodelos', 'Los factores de ALS y los positivos de un usuario.', 'El puntaje de una película, partido en lo que aporta cada película que le gustó.',
                  'El modelo deja de ser una caja negra para un puntaje concreto.', '<a href="#ae-explicar">El puntaje, partido</a>', 'unos 30 min'), ''))
add(W('python', 'reco/explicar.py', 'Arma la ecuación de ALS de una persona, la resuelve y parte el puntaje de una película en aportes.',
      '<code>reco explicar</code> y la API (el fold-in).', 'V, las películas elegidas con su confianza, λ y una película.',
      'El vector de la persona; o el puntaje y los aportes más grandes.', 'explicar',
      ['Calcular VᵀV una vez: es igual para todas las personas.', 'Sumarle λ y la parte de las películas elegidas: A y b.',
       'Resolver A x = b para el vector de la persona.', 'Para explicar: resolver A w = vᵢ y multiplicar cada película elegida por w y por su confianza.'],
      [('"""', [('def gram', 'VᵀV en float64: los factores vienen en float32, y la ecuación se resuelve mejor con más precisión.'),
                ('def ecuacion', 'La ecuación de la <a href="#ae-als">figura ML03.5</a>, solo con las películas elegidas.'),
                ('A = YtY + reg', '<code>Y.T * (c - 1)</code> multiplica cada columna de Yᵀ por su confianza menos 1; después <code>@ Y</code> suma los productos v vᵀ.'),
                ('return A, Y.T @ c', 'b = Σ c v.')]),
       ('def factor_de', [('return np.linalg.solve(A, b)', 'El vector de la persona, sin reentrenar nada.'),
                          ('def explicar', 'El puntaje partido.'),
                          ('w = np.linalg.solve(A, V[item]', 'w = A⁻¹ vᵢ: un solo sistema, sirva para todas las películas elegidas.'),
                          ('aportes = np.asarray(conf', 'Cada aporte: c · vⱼ · w. Su suma es el puntaje recalculado.'),
                          ('orden = np.argsort', 'Los n aportes más grandes; <code>stable</code> desempata por posición.')]),
       ('def mostrar', [('f = factores.cargar(modo, "als")', 'Solo ALS: BPR no tiene esta ecuación.'),
                        ('pos = train[', 'Los positivos del usuario en el entrenamiento: las películas elegidas.'),
                        ('conf = np.full', 'Todas con la misma confianza, 1 + α, porque cada positivo vale 1.'),
                        ('print(f"puntaje del modelo', 'Los dos puntajes, para compararlos.')])]))
add(callout('def', 'Por qué dos puntajes', '<p>El «puntaje del modelo» es el producto de los vectores que guardó el entrenamiento. El «recalculado» resuelve la ecuación de la persona con V fija. Si el entrenamiento llegó a su punto fijo, coinciden; si las 15 vueltas no alcanzaron, difieren un poco, porque la última vuelta resolvió V con una U que después no se volvió a actualizar. Una diferencia en el segundo decimal es normal. Una diferencia grande dice que algo no cuadra: otra α, otro λ o un archivo de otra corrida.</p>'))
add(predict('ml03-p-explicar'))
add(try_('''uv run reco para-ti 1 --k 3
uv run reco explicar 1 &lt;un id de la lista&gt;''', 'Usa un id de la lista de <code>para-ti</code>. <code>explicar</code> imprime el id y el título, <code>puntaje del modelo: …</code>, <code>puntaje recalculado: …, con … películas que le gustaron</code> y cinco líneas con un aporte y un título. Anota la diferencia entre los dos puntajes.'))
add(errs([('el usuario no tiene positivos o la película no estaba en el entrenamiento', 'usa un usuario con positivos y una película que aparezca en el entrenamiento: cualquiera de su lista de <code>para-ti</code> sirve.'),
          ('KeyError: 3114', 'esa película no tiene título en <code>peliculas.parquet</code>: el id está mal escrito.')]))

# ---------- paso 6
add(step('paso-api', 'Paso 6. La API',
         step_map('api curl dmodelos parquet', 'Los factores de ALS y la partición.', 'Una API con dos rutas: la lista de alguien conocido y la de alguien nuevo.',
                  'La lista deja de ser un comando y pasa a ser una request.', '<a href="#ae-foldin">Alguien nuevo</a>', 'unos 40 min'), ''))
add(W('python', 'reco/api.py', 'Sirve la lista de una persona conocida desde sus factores, y la de alguien nuevo con el fold-in.', 'curl, y <code>tests/test_api.py</code>.',
      'Un id con <code>k</code> y <code>diversidad</code>; o una lista de películas en JSON.', 'JSON con la fuente, el modelo, la versión, los milisegundos y la lista.', 'api dmodelos parquet',
      ['La primera vez, cargar los factores, lo que vio cada usuario, los títulos y lo popular, y calcular VᵀV.',
       'Para un usuario conocido: sus puntajes, sin lo visto, con MMR si hay peso. Sin vector: lo popular.',
       'Para alguien nuevo: las películas que tienen fila en V, su vector con la fórmula de ALS, y la lista. Sin ninguna conocida: lo popular.',
       'Responder siempre con la misma forma, y con cuánto tardó.'],
      [('"""', [('from functools import lru_cache', 'Para cargar los datos una sola vez por proceso.'),
                ('app = FastAPI', 'El título aparece en <code>/docs</code>.')]),
       ('class Datos', [('self.YtY =', 'VᵀV se calcula una vez al cargar, no en cada fold-in.'),
                        ('def items', 'De índices de V a la respuesta: id, título y puntaje con cuatro decimales.'),
                        ('def popular', 'Lo popular sin lo que se excluye; sin puntaje, porque no viene del modelo.')]),
       ('@lru_cache', [('@lru_cache', 'La primera request carga y las demás reusan. Reentrenar no cambia lo que sirve la API hasta reiniciarla.'),
                       ('raise HTTPException(status_code=503', 'Sin factores, un 503 con el comando que falta.'),
                       ('vistos = {int(u)', 'Todo lo que vio cada usuario en el entrenamiento, para no recomendarlo.'),
                       ('populares = [', 'El conteo de ML01: la lista de quien no tiene vector.'),
                       ('K = Annotated', 'Los rangos de <code>k</code> y de <code>diversidad</code>, escritos una vez: FastAPI responde 422 fuera de ellos.'),
                       ('def respuesta', 'La misma forma en todas las respuestas; <code>**extra</code> agrega <code>userId</code> o <code>ignoradas</code>.')]),
       ('@app.get("/salud")', [('@app.get("/salud")', 'Depende de <code>datos</code>: si responde 200, el modelo está cargado.'),
                               ('p = d.f.puntajes(user_id)', 'El vector de la persona por V: unas 9 000 multiplicaciones de 64 números.'),
                               ('return respuesta(d, "popular"', 'Quien no tiene vector recibe lo popular, y la respuesta lo dice.'),
                               ('idx = factores.elegir', 'La misma función que mide el informe: lo que se sirve es lo que se midió.')]),
       ('class Pedido', [('vistos: list[int]', 'Hasta 500 ids: el tope evita que una request arme una ecuación con todo el catálogo.')]),
       ('@app.post', [('if d.f.nombre != "als"', 'BPR no tiene ecuación cerrada: 409, el conflicto entre lo que se pide y lo que está cargado.'),
                      ('ignoradas = sorted', 'Las que no tienen fila en V se informan, no se esconden.'),
                      ('if len(idx) == 0', 'Ninguna conocida: lo popular, sin lo que trajo.'),
                      ('conf = np.full', 'Cada película traída cuenta como un positivo: confianza 1 + α.'),
                      ('p = d.f.V @ explicar.factor_de', 'El fold-in: el vector de la persona y, con él, sus puntajes.')])]))
add(pydef('<code>Annotated[int, Query(ge=1, le=50)]</code> es un tipo con reglas: FastAPI lee las reglas y valida antes de llamar a la función. <code>Depends(datos)</code> le dice a FastAPI que llame a <code>datos()</code> y le pase el resultado; las pruebas reemplazan esa función con <code>app.dependency_overrides</code>. <code>**extra</code> recibe los argumentos con nombre que sobran en un diccionario, y <code>{**extra}</code> los vuelve a poner.'))
add(predict('ml03-p-foldin'))
add(try_('''uv run reco servir
# en otra terminal
curl -s "http://127.0.0.1:8000/v1/usuarios/1/para-ti?k=3"
curl -s -X POST http://127.0.0.1:8000/v1/para-ti -H "Content-Type: application/json" -d '{"vistos": [1, 3114, 2355], "k": 3}' ''',
          'La primera respuesta trae <code>"fuente":"modelo"</code>, <code>"userId":1</code> y tres películas. La segunda, <code>"fuente":"fold-in"</code>, <code>"ignoradas":[]</code> y tres películas que no son ninguna de las tres que mandaste (Toy Story, Toy Story 2 y A Bug\'s Life, si están en el entrenamiento). Repite la primera y compara <code>ms</code>: la primera request carga los datos y tarda más. Anota el <code>ms</code> de la segunda vez.'))
add(callout('tradeoff', 'Por qué no hay caché', '<p>En ML01 y ML02, la lista se calculaba de noche y se guardaba en Redis. Aquí el puntaje de una persona es una multiplicación de una matriz de unos 9 000 × 64 por un vector, más un ordenamiento: lo mides en el paso. Si tarda pocos milisegundos, una caché agregaría una pieza que se cae y listas viejas, sin ganar casi nada. Con millones de películas cambia: ahí entra la búsqueda vectorial de ML04.</p>'))
add(errs([('{"detail":"falta datos/modelos/por-usuario/als.npz: corre uv run reco entrenar"}', 'corre <code>uv run reco entrenar</code> y reinicia la API: el 503 no queda en caché, pero un modelo viejo sí.'),
          ('{"detail":"el fold-in necesita ALS: BPR no tiene una fórmula cerrada"}', 'la API corre con <code>RECO_MODELO=bpr</code>. Reiníciala sin esa variable.')]))
add(done(['La lista de un usuario conocido, desde sus factores, por HTTP.', 'La lista de alguien nuevo, sin reentrenar.', 'Quien no tiene vector recibe lo popular, y la respuesta lo dice.'],
         'curl -s "http://127.0.0.1:8000/v1/usuarios/99999/para-ti?k=3"', '<code>"fuente":"popular"</code> y tres películas con <code>"puntaje":null</code>: el usuario 99999 no existe, y la API responde igual.'))
