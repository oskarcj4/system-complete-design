# ML05, parte 2: endpoints, dependencias, infraestructura y el paso a paso en tres hitos.

# ---------------------------------------------------------------- endpoints
add('<h2 id="endpoints">Los endpoints</h2>\n')
add('<p>Hay comandos y una API. Los comandos que reciben <code>--modo</code> usan <code>por-usuario</code> si no dices otra cosa:</p>\n')
add(table(['Comando', 'Qué hace'], [
    ['<code>uv run reco descargar</code>, <code>convertir</code>, <code>partir</code> y <code>azar</code>', 'Los del laboratorio de ML00, sin cambios.'],
    ['<code>uv run reco features</code>', 'Arma las filas de entrenamiento y de prueba y las guarda en Parquet. Con <code>--fuga</code>, la versión tramposa de la falla 1.'],
    ['<code>uv run reco entrenar</code>', 'Entrena el binario y LambdaMART, imprime la importancia de cada feature y ajusta la curva isotónica.'],
    ['<code>uv run reco informe</code>', 'NDCG@10 y recall@10 de cada orden contra el conteo, con intervalos, y la calibración del binario.'],
    ['<code>uv run reco ranking 1</code>', 'El top de un usuario de prueba con sus diez features y su etiqueta. Opciones: <code>--ranker</code> y <code>--k</code>.'],
    ['<code>uv run reco servir</code>', 'Levanta la API en <code>127.0.0.1</code>, en el puerto 8000 o el de <code>--puerto</code>.'],
    ['<code>uv run python fallas.py fuga</code>, <code>skew</code> o <code>grupos</code>', 'Provoca una de las tres fallas.'],
    ['<code>uv run pytest</code>', 'Las 36 pruebas, sin red y sin los datos.'],
]))
add(f'<p>Y la API {REF}, con dos rutas. Las dos son <code>GET</code> porque no cambian nada (<a href="../modules/m02-apis.html#metodos">M02</a>).</p>\n')
add('''<div class="endpoint">
  <div class="ep-head"><span class="ep-method" data-m="GET">GET</span><code class="ep-path">/v1/usuarios/{user_id}/ranking</code></div>
  <p class="ep-desc">Las películas ordenadas para una persona en un instante. Parámetros opcionales: <code>k</code>, de 1 a 50, por defecto 10, y <code>en</code>, un instante en formato ISO 8601; sin él, un segundo después del último evento del entrenamiento.</p>
  <div class="ep-body">
    <p class="ep-sec">Request</p>
<pre data-lang="http"><code>GET /v1/usuarios/1/ranking?k=1&amp;en=2018-01-10T00:00:00 HTTP/1.1
Host: 127.0.0.1:8000</code></pre>
    <p class="ep-sec">Respuesta 200, con los datos de juguete de <code>tests/test_api.py</code></p>
<pre data-lang="json"><code>{
  "userId": 1,
  "en": "2018-01-10 00:00:00",
  "ranker": "prueba",
  "zona": "UTC",
  "historia": 2,
  "candidatos": 1,
  "ms": …,
  "items": [
    {"movieId": 3, "titulo": "C", "puntaje": 1.0, "pos_cand": 1, "probabilidad": null}
  ]
}</code></pre>
    <p class="ep-sec">Códigos de respuesta</p>
    <ul class="ep-responses">
      <li><span class="st st--2xx">200</span><span>El orden. <code>probabilidad</code> es <code>null</code> con LambdaMART, que no la produce; con <code>RECO_RANKER=binario</code> es la calibrada. <code>historia</code> es cuántas calificaciones tenía la persona en ese instante.</span></li>
      <li><span class="st st--4xx">404</span><span>No había ninguna película candidata antes de ese instante: <code>{"detail": "sin candidatos antes de 2017-12-31 00:00:00"}</code>.</span></li>
      <li><span class="st st--4xx">422</span><span>Un <code>k</code> fuera de 1 a 50, o un <code>en</code> que no es una fecha.</span></li>
      <li><span class="st st--5xx">503</span><span>Falta el modelo, o <code>RECO_RANKER</code> no es <code>binario</code> ni <code>lambdamart</code>.</span></li>
    </ul>
  </div>
</div>
<div class="endpoint">
  <div class="ep-head"><span class="ep-method" data-m="GET">GET</span><code class="ep-path">/salud</code></div>
  <p class="ep-desc">Si la API está viva, qué ranker sirve, con qué zona cuenta los días y hasta dónde llegan sus datos. La primera vez carga todo.</p>
  <div class="ep-body">
    <p class="ep-sec">Respuesta 200</p>
<pre data-lang="json"><code>{"api": "ok", "ranker": "lambdamart", "zona": "UTC", "eventos": …, "ahora": "…"}</code></pre>
    <p class="ep-sec">Códigos de respuesta</p>
    <ul class="ep-responses">
      <li><span class="st st--2xx">200</span><span>El modelo y los datos están cargados.</span></li>
      <li><span class="st st--5xx">503</span><span>Falta el modelo.</span></li>
    </ul>
  </div>
</div>
''')

# ---------------------------------------------------------------- dependencias
add('<h2 id="dependencias">Dependencias</h2>\n')
add(table(['Dependencia', 'Para qué'], [
    ['<code>numpy</code> 2.5.5', 'Los grupos, la curva isotónica y el bootstrap.'],
    ['<code>pandas</code> 3.1.1', 'Las consultas, las filas y el informe como tablas.'],
    ['<code>pyarrow</code> 26.0.1', 'Leer y escribir Parquet.'],
    ['<code>duckdb</code> 2.0.1', 'El SQL de las features, con el ASOF JOIN, sobre las tablas en memoria.'],
    ['<code>lightgbm</code> 4.7.0', 'Los dos rankers.'],
    ['<code>scikit-learn</code> 1.9.1', 'La regresión isotónica y la envoltura de LightGBM para entrenar.'],
    ['<code>fastapi</code> 0.165.0 y <code>uvicorn</code> 0.54.0', 'La API y su servidor.'],
    ['<code>pytest</code> 9.2.0, <code>hypothesis</code> 6.170.17 y <code>httpx</code> 0.29.0 (grupo <code>dev</code>)', 'Las pruebas; <code>httpx</code> lo usa el <code>TestClient</code>.'],
]))
add(f'<p>Las versiones se verificaron en PyPI el 28 de diciembre de 2026 {DOC}: existen, no están retiradas y publican ruedas para Python 3.13. Son las mismas que usa el resto de la serie. De algunas ya hay versiones más nuevas; actualízalas de a una y con las pruebas a mano, después de terminar la guía.</p>\n')
add(W('toml', 'pyproject.toml', 'Declara el proyecto, sus dependencias exactas y el comando <code>reco</code>.', '<code>uv sync</code> y <code>uv run</code>.',
      'Nada: lo escribes una vez.', 'Un entorno con Python 3.13 y el comando <code>reco</code>.', 'terminal cli',
      ['Nombrar el proyecto y pedir Python 3.13 o más nuevo.', 'Listar las dependencias con su versión exacta, y las de prueba en el grupo <code>dev</code>.',
       'Crear el comando <code>reco</code> y decir dónde están el paquete y las pruebas.'],
      [('[project]', [('"duckdb==', 'DuckDB va dentro del proceso: no hay servidor que levantar.'),
                      ('"lightgbm==', 'El paquete trae la librería compilada; no compila nada en tu máquina.'),
                      ('dev = ', 'Las pruebas, separadas: <code>uv sync</code> las instala, pero no van a producción.')]),
       ('[project.scripts]', [('reco = "reco.cli:main"', 'El comando <code>reco</code> llama a la función <code>main</code> de <code>reco/cli.py</code>.'),
                              ('[tool.pytest', 'pytest busca las pruebas en <code>tests/</code>.')])]))

# ---------------------------------------------------------------- infraestructura
add('<h2 id="infraestructura">La infraestructura</h2>\n')
add('<p>Un proyecto de Python y una carpeta de datos. No hay contenedores: nada de esta guía necesita un servidor aparte de la API. Así queda cuando termines:</p>\n')
add(code('bash', '''ml05-ranker/
├── .python-version, .gitignore, pyproject.toml
├── fallas.py             las fallas: fuga, skew y grupos
├── reco/
│   ├── __init__.py
│   ├── config.py         rutas y constantes
│   ├── cli.py            los nueve comandos
│   ├── descargar.py, convertir.py, partir.py,
│   │   metricas.py, evaluar.py, azar.py     el laboratorio de ML00
│   ├── popular.py, bootstrap.py             de ML01
│   ├── consultas.py      quién pide, en qué t, y sus etiquetas
│   ├── features.py       el SQL de DuckDB
│   ├── lote.py           filas de entrenamiento y de prueba
│   ├── ranker.py         binario y LambdaMART
│   ├── calibrar.py       isotónica, log loss y ECE
│   ├── informe.py        NDCG contra el conteo
│   └── api.py            GET ranking
├── tests/
│   ├── conftest.py       seis eventos resueltos a mano
│   ├── test_consultas.py, test_features.py, test_ranker.py,
│   │   test_calibrar.py, test_api.py
│   └── test_metricas.py, test_partir.py, test_evaluar.py,
│       test_bootstrap.py                    del laboratorio
└── datos/                la crean los comandos; no va a Git'''))
add(whole('text', '.python-version', rd('.python-version'), 'La versión de Python del proyecto.', '<code>uv</code>.', 'Nada.', 'Python 3.13.', 'terminal'))
add(whole('text', '.gitignore', rd('.gitignore'), 'Lo que no se sube: los datos, el entorno y las cachés.', 'Git.', 'Nada.', 'Un repositorio sin datos de MovieLens.', 'terminal'))
add(whole('python', 'reco/__init__.py', rd('reco/__init__.py'), 'Marca la carpeta como paquete de Python.', '<code>import reco</code>.', 'Nada.', 'El paquete <code>reco</code>.', 'cli'))

# ---------------------------------------------------------------- paso a paso
add('<h2 id="paso-a-paso">Paso a paso</h2>\n')
add(hito(1, 3, 180, 'Filas sin fugas', 'El laboratorio, las consultas y las diez features de cada candidato, guardadas en Parquet.',
         [('paso-laboratorio', 'El laboratorio y los comandos'), ('paso-consultas', 'Las consultas'), ('paso-features', 'Las features en DuckDB'), ('paso-lote', 'El lote')]))

# ---------- paso 1
add(step('paso-laboratorio', 'Paso 1. El laboratorio y los comandos',
         step_map('laboratorio cli config crudo parquet particion', 'Un proyecto vacío con su <code>pyproject.toml</code>.',
                  'Los datos descargados y partidos; <code>reco --help</code> con nueve comandos.',
                  'Desde aquí se mide igual que en las guías anteriores.', '<a href="#ae-repaso">Lo que viene de las guías anteriores</a>', 'unos 30 min'), ''))
add('<p>Ocho módulos vienen de ML00 y ML01 sin cambios. Cópialos del <a href="#anexo-laboratorio">anexo</a>: esta guía solo usa lo que sale de esa caja. Aquí van completos los dos que cambian, <code>config.py</code> y <code>cli.py</code>, y el conteo.</p>\n')


def caja():
    f = 'fml05n'
    b = []
    b.append(box(20, 80, 130, 56, 'GroupLens', 'ml-latest-small', 'external'))
    b.append('<rect class="dg-frame" x="180" y="16" width="360" height="200" rx="8"/>')
    b.append(text(192, 34, 'el laboratorio (anexo)', 'dg-group'))
    mods = [('descargar.py', 'zip con MD5'), ('convertir.py', 'CSV a Parquet'), ('partir.py', 'train y test'),
            ('metricas.py, evaluar.py', 'recall, NDCG'), ('azar.py', 'el piso'), ('bootstrap.py', 'intervalos')]
    for k, (a, s) in enumerate(mods):
        x = 192 + (k % 2) * 172
        y = 46 + (k // 2) * 54
        b.append(f'<rect class="dg-layer" style="--c: var(--l-service)" x="{x}" y="{y}" width="164" height="42" rx="6"/>')
        b.append(text(x + 8, y + 18, a, 'dg-small'))
        b.append(text(x + 8, y + 33, s, 'dg-tiny'))
    b.append(edge(f, 'M150 108 H178'))
    for k, a in enumerate(['partir.cargar', 'popular.conteo', 'evaluar.por_usuario', 'metricas.ndcg_at_k', 'bootstrap.diferencia']):
        y = 18 + k * 40
        b.append(f'<rect class="dg-box" x="576" y="{y}" width="184" height="32" rx="6"/>')
        b.append(text(668, y + 21, a, 'dg-tiny dg-mono', 'middle'))
    b.append(edge(f, 'M540 116 H574'))
    return svg(f, 770, 228, 'El laboratorio como caja negra',
               'A la izquierda, GroupLens. En el centro, el laboratorio: descargar, convertir, partir, metricas y evaluar, azar y bootstrap. A la derecha, las cinco funciones que usa esta guía: partir.cargar, popular.conteo, evaluar.por_usuario, metricas.ndcg_at_k y bootstrap.diferencia.', '\n'.join(b))


add(figure(caja(), '<b>Figura ML05.L.</b> Lo que entra, los módulos y las funciones que esta guía llama.'))
add(W('python', 'reco/config.py', 'Junta las rutas y las constantes.', 'Todos los módulos.',
      'Variables de entorno opcionales: <code>RECO_DATOS</code>, <code>RECO_UMBRAL</code>, <code>RECO_ZONA</code> y <code>RECO_RANKER</code>.',
      'Constantes.', 'config',
      ['Decir dónde viven los datos y sus carpetas.', 'Copiar las constantes del laboratorio.', 'Fijar cuántos candidatos, qué k, qué ventana y cuánto se aparta para calibrar.',
       'Fijar los árboles y la zona horaria del lote y del servicio.'],
      [('"""', [('DATOS = Path', 'La raíz de los datos, que se puede mover con <code>RECO_DATOS</code>.'),
                ('FEATURES = DATOS', '<code>features/</code> y <code>modelos/</code> son de esta guía.'),
                ('MD5_ZIP =', 'La huella del zip de ML00: si no coincide, la descarga falla.')]),
       ('UMBRAL_POSITIVO', [('UMBRAL_POSITIVO', 'Un 4 o más es positivo, como en toda la serie.'),
                            ('CANDIDATOS = 200', 'Doscientos candidatos por consulta, diez en la lista, 30 días de ventana.'),
                            ('MIN_HISTORIA = 5', 'Con menos de 5 eventos no hay consulta de entrenamiento: no queda pasado que mirar.'),
                            ('ARBOLES = {', 'Los mismos árboles para los dos rankers, con semilla y modo determinista para que dos corridas den lo mismo.'),
                            ('ZONA_LOTE = "UTC"', 'El lote cuenta los días en UTC. <code>RECO_ZONA</code> cambia la del servicio, y es la puerta del skew.')])]))
add(whole('python', 'reco/popular.py', rd('reco/popular.py'), 'El conteo de ML01: cuántos positivos tiene cada película, y un recomendador con las más contadas que no viste.',
          '<code>informe.py</code>, como línea base.', 'El entrenamiento.', 'Una serie ordenada y una función con la firma del evaluador.', 'laboratorio'))
add(f'<p>Es el <a href="{ML1}#paso-popular">paso 2 de ML01</a> sin el decaimiento, la bayesiana ni el género.</p>\n')
add(W('python', 'reco/cli.py', 'Define los nueve comandos <code>reco</code> y le pasa a cada uno sus opciones.', 'Tu terminal, con <code>uv run reco …</code>.',
      'Los argumentos de la línea de comandos.', 'Lo que imprima cada comando.', 'cli terminal',
      ['Escribir una función corta por comando que importa su módulo y lo llama.', 'Para <code>ranking</code>, puntuar las filas de un usuario e imprimirlas en orden.',
       'Armar el analizador con un subcomando por función.', 'Leer los argumentos y llamar a la función del comando.'],
      [('"""', [('MODOS =', 'Las dos particiones del laboratorio.'),
                ('def _descargar', 'Cada comando importa su módulo adentro: <code>reco --help</code> arranca sin cargar LightGBM.')]),
       ('def _azar', [('def _features', 'Los tres comandos propios de la guía pasan la opción <code>--fuga</code> a quien la necesita.')]),
       ('def _ranking', [('filas = filas[filas["userId"]', 'Las filas de prueba de ese usuario, ya calculadas por <code>reco features</code>.'),
                         ('orden = informe.listas', 'El mismo orden que usa el informe.')]),
       ('def _servir', [('uvicorn.run', 'La API escucha solo en <code>127.0.0.1</code>.'),
                        ('def _modo', '<code>por-usuario</code> por defecto: cada usuario tiene pasado y futuro.'),
                        ('for nombre, f, ayuda in [("partir"', 'Tres comandos que solo necesitan el modo.')]),
       ('    for nombre, f, ayuda in [("features"', [('"--fuga"', 'La opción existe solo para la falla 1.'),
                                                 ('s = sub.add_parser("ranking"', 'El usuario es un argumento; el ranker y k, opciones.'),
                                                 ('a.f(a)', 'Cada subcomando guardó su función en <code>f</code>.')])]))
add(predict('ml05-p-laboratorio'))
add(try_('''uv sync
uv run reco descargar
uv run reco convertir
uv run reco partir''', '<code>descargar</code> confirma el MD5, <code>convertir</code> dice cuántas filas tiene cada Parquet y <code>partir</code> imprime un JSON con <code>train</code>, <code>test</code> y <code>usuarios_prueba</code>. MovieLens small documenta 100 836 calificaciones de 610 personas: <code>train</code> más <code>test</code> tiene que dar ese total.'))
add(errs([('ChecksumInvalido: … MD5 …', 'la descarga quedó incompleta: borra <code>datos/crudo/ml-latest-small.zip</code> y repite.'),
          ('OSError: … libomp.dylib …', 'en macOS falta OpenMP: <code>brew install libomp</code>. Aparece recién al importar LightGBM.'),
          ('ModuleNotFoundError: No module named \'reco\'', 'corre los comandos con <code>uv run</code> desde la carpeta que tiene <code>pyproject.toml</code>.')]))

# ---------- paso 2
add(step('paso-consultas', 'Paso 2. Las consultas: quién, cuándo y qué vio después',
         step_map('consultas particion', 'El entrenamiento y la prueba de <code>partir</code>.', 'Dos tablas: consultas <code>(qid, userId, t)</code> y etiquetas <code>(qid, movieId)</code>.',
                  'Una persona deja de ser un montón de filas y pasa a ser una pregunta con fecha.', '<a href="#ae-consulta">Una consulta y sus candidatos</a>', 'unos 25 min'), ''))
add('<p>Para medir, la consulta de una persona es su primer instante de prueba. Para entrenar no se puede tocar la prueba, así que se repite el truco un nivel adentro: el último 10&#8239;% de su entrenamiento hace de futuro.</p>\n')
add(figure(compare('fml05c', 'De dónde sale t en cada conjunto',
                   'Dos columnas: para entrenar, t es un evento del final del entrenamiento; para medir, t es el primer evento de prueba.',
                   ['una persona con 10 eventos', 't = su evento número 10', 'etiquetas: los positivos desde t', 'features: sus 9 eventos anteriores', 'con menos de 5 eventos, no hay consulta'],
                   ['todo su entrenamiento es pasado', 't = su primer evento de prueba', 'etiquetas: los positivos de prueba', 'features: solo el entrenamiento', 'sin positivos de prueba, no se mide'],
                   'Para entrenar', 'Para medir', bad_left=False),
              '<b>Figura ML05.10.</b> Las dos formas de elegir t. La del entrenamiento nunca mira la prueba.'))
add(W('python', 'reco/consultas.py', 'Arma las consultas y sus etiquetas.', '<code>lote.py</code>, <code>informe.py</code> y <code>fallas.py</code>.',
      'El entrenamiento o la prueba.', 'La tabla de consultas y la de etiquetas.', 'consultas',
      ['Numerar las consultas con <code>qid</code>, en orden de usuario.', 'Etiquetar como positivo lo calificado con 4 o más desde t.',
       'Para entrenar, tomar el último tramo de cada persona y usar su primer instante como t.', 'Para medir, tomar el primer evento de prueba de quien tenga algún positivo.'],
      [('"""', [('q.insert(0, "qid"', 'El <code>qid</code> sigue el orden de <code>userId</code>: así las filas de una consulta quedan juntas.'),
                ('pos = pos[pos["ts"] >= pos["t"]]', 'Las etiquetas miran <b>desde</b> t. Las features, solo <b>antes</b>. Los dos conjuntos no se tocan.')]),
       ('def de_entrenamiento', [('cuantos = (n * fraccion)', 'El 10&#8239;% de los eventos de cada persona, al menos uno.'),
                                 ('ventana = df[', 'Sus últimos eventos, si tiene 5 o más.'),
                                 ('def de_prueba', 'Solo personas con algún positivo de prueba: sin él, el NDCG no está definido.')])]))
add(predict('ml05-p-consultas'))
add(try_('uv run python -c "from reco import consultas, partir; q, e = consultas.de_entrenamiento(partir.cargar(\'por-usuario\')[0]); print(len(q), len(e)); print(q.head(3))"',
         'Dos números, las consultas y las etiquetas, y las primeras tres consultas. En MovieLens small cada persona tiene al menos 20 calificaciones, así que todas pasan el mínimo de 5: con las 610 en el entrenamiento, el primer número tiene que ser 610.'))
add(errs([('FileNotFoundError: … datos/particion/por-usuario/train.parquet', 'corre <code>uv run reco partir</code>.')]))

# ---------- paso 3
add(step('paso-features', 'Paso 3. Las features, en DuckDB',
         step_map('features parquet consultas', 'El log de eventos, las películas y las consultas.', 'Una fila por consulta y candidato, con diez features.',
                  'Cada número lleva implícita una fecha: nada posterior a t.', '<a href="#ae-pit">Point-in-time</a>', 'unos 60 min'), ''))
add('<p>Es el corazón de la guía. El SQL arma una cadena de tablas temporales y lo importante de cada una es su condición de fecha. La misma función sirve al lote y a la API: no hay una segunda versión de las features que se pueda desincronizar.</p>\n')
add(figure(flow('fml05s', 'La cadena de CTE del SQL',
                'Ocho tablas temporales: por_instante agrupa los eventos; acum los acumula; grilla cruza consultas con películas; pit une cada par con su acumulado anterior a t; vistos saca lo ya calificado; ordenados numera por popularidad; elegidos deja los 200 primeros; y las features de película, persona y pareja se unen al final.',
                [('por_instante', 'eventos por película y ts'), ('acum', 'acumulado en el tiempo'), ('grilla', 'consultas × películas'), ('pit', 'ASOF: ts < t'),
                 ('vistos', 'lo que ya calificó'), ('ordenados', 'row_number por popularidad'), ('elegidos', 'los 200 primeros'), ('features', 'película, persona, pareja')], 'db'),
              '<b>Figura ML05.11.</b> Las tablas del SQL, en orden.'))
add(callout('def', 'La cuenta de la grilla', '<p>Cruzar las consultas con las películas da muchas filas: con 610 consultas y como mucho 9 742 películas son hasta 5 942 620 pares antes de filtrar. Entra en memoria, y es lo que la API hace para una sola consulta: unas 9 742 filas por request.</p>'))
add(W('python', 'reco/features.py', 'Arma candidatos y features con un SQL point-in-time, y los etiqueta.', '<code>lote.py</code>, <code>cli.py</code>, <code>fallas.py</code> y la API.',
      'Eventos, películas y consultas como DataFrames.', 'Una tabla ordenada por consulta y posición del candidato.', 'features',
      ['Acumular por película los positivos, las calificaciones y su suma, instante por instante.', 'Cruzar consultas con películas y unir cada par con el acumulado anterior a t.',
       'Sacar lo que la persona ya vio, ordenar por popularidad y quedarse con 200.', 'Calcular las features de la película, de la persona y de la afinidad entre las dos.',
       'En la versión con fuga, calcular lo mismo sin mirar la fecha.', 'Registrar las tablas en DuckDB, correr el SQL y devolver el resultado.'],
      [('"""', [('FEATURES = [', 'Las diez columnas que ven los rankers, en este orden.'),
                ('por_instante AS (', 'Varios eventos en el mismo segundo se agrupan antes: el ASOF necesita una fila por película e instante.')]),
       ('acum AS (', [('WINDOW w AS', 'La ventana suma desde el primer instante hasta el actual, película por película.'),
                      ('CROSS JOIN', 'Cada consulta contra cada película; <code>t30</code> es t menos 30 días.'),
                      ('ASOF JOIN acum a', 'La línea que evita la fuga: el último acumulado con <code>a.ts</code> estrictamente menor que <code>q.t</code>.')]),
       ('vistos AS (', [('e.ts < q.t', 'Lo ya visto, también hasta t: lo que calificó después todavía es candidato.'),
                        ('row_number() OVER', 'El candidato 1 es el más popular en ese instante; el empate lo decide el <code>movieId</code>.'),
                        ('ASOF LEFT JOIN acum h', 'Un segundo ASOF, a t menos 30 días, para restar y obtener los positivos del último mes.')]),
       ('ITEM_PIT = """', [('suma_acum / n_acum', 'La versión honesta: todo sale del acumulado anterior a t.'),
                           ('ITEM_FUGA = """', 'La tramposa, para la falla 1: los totales de la película salen de <code>todo</code>, sin fecha.')]),
       ('USUARIO_SQL = """', [('date_diff(\'second\'', 'Días con decimales desde su última calificación.'),
                              ('e.dia = q.dia', '«Hoy» es el día del calendario; la zona con la que se calculó <code>dia</code> cambia este número.'),
                              ('generos_usuario AS (', 'Cuántos de sus positivos tienen cada género.')]),
       ('positivos_usuario AS (', [('max(CAST(gu.n AS DOUBLE) / p.n)', 'De los géneros de la película, el que más aparece en sus positivos, como fracción.')]),
       ('SELECT c.qid, c.userId', [('coalesce(a.afinidad, 0)', 'Sin historia o sin género en común, 0.'),
                                   ('ORDER BY c.qid', 'El orden que LambdaMART necesita: cada consulta junta.'),
                                   ('def sql(fuga', 'Arma una de las dos versiones. En la honesta, el perfil sale de <code>eventos</code> y exige <code>e.ts &lt; q.t</code>.'),
                                   ('dt.tz_convert(zona)', 'Los instantes están en UTC sin zona: se marcan, se convierten y se toma el día.')]),
       ('def _eventos', [('dia_local(e["ts"], zona)', 'El día de cada evento, visto desde la zona pedida.'),
                         ('def generos_de', 'Una fila por película y género, para unir con SQL.')]),
       ('def armar', [('raise ValueError', 'La versión con fuga no se puede pedir sin darle el futuro a propósito.')]),
       ('    con = duckdb.connect()', [('con.register("eventos"', 'DuckDB consulta los DataFrames sin copiarlos a una base.'),
                                       ('"umbral": config', 'Los valores van como parámetros, no pegados en el texto del SQL.'),
                                       ('con.close()', 'La conexión vive lo que dura la llamada.')]),
       ('def etiquetar', [('how="left"', 'Los candidatos sin etiqueta quedan con 0; las etiquetas que no son candidatas se pierden.')])]))
add(predict('ml05-p-features'))
add(try_('uv run pytest -q tests/test_features.py', '<code>5 passed</code>. Necesita <code>tests/conftest.py</code> y <code>tests/test_features.py</code>, que están en <a href="#comprueba-pruebas">Las pruebas</a>: cópialos ahora y lee ahí la cuenta de cada número.'))
add(errs([('duckdb.ParserException: … syntax error at or near "ASOF"', 'tu DuckDB es viejo: revisa con <code>uv run python -c "import duckdb; print(duckdb.__version__)"</code> que sea 2.0.1.'),
          ('ValueError: la versión con fuga necesita todo', 'es la guarda del paso: solo <code>lote.py</code> con <code>fuga=True</code> pasa los dos conjuntos.')]))

# ---------- paso 4
add(step('paso-lote', 'Paso 4. El lote: filas de entrenamiento y de prueba',
         step_map('lote dfeatures consultas features', 'Las consultas y la función de features.', '<code>features/por-usuario/entrenar.parquet</code> y <code>prueba.parquet</code>.',
                  'Lo que antes eran calificaciones ahora es una tabla para aprender.', f'<a href="{M43}#feature-store">El feature store (M43)</a>', 'unos 25 min'), ''))
add('<p>El lote calcula una vez lo que se puede calcular antes, y lo guarda. Además imprime el dato que dice hasta dónde puede llegar el ranker: cuántos positivos entraron entre los candidatos.</p>\n')
add(figure(flow('fml05l2', 'Lo que hace el lote por cada conjunto',
                'Cuatro cajas: cargar la partición; armar las consultas; armar las features y etiquetarlas; guardar el Parquet e imprimir un resumen en JSON.',
                [('Partición', 'train y test'), ('Consultas', 'con sus etiquetas'), ('Features', 'y la columna y'), ('Parquet', 'más un JSON')], 'db'),
              '<b>Figura ML05.12.</b> El lote. Los dos conjuntos leen las features del mismo entrenamiento.'))


def fila_fig():
    f = 'fml05e'
    b = []
    b.append(text(20, 24, 'una fila de entrenar.parquet', 'dg-group'))
    for x, w, head, sub, layer in [(20, 170, 'qid, userId, movieId', 'quién y qué', 'client'), (200, 130, 'pos_cand', '+ 4 de película', 'db'),
                                   (340, 160, 'n_usuario …', '4 de la persona', 'service'), (510, 120, 'afinidad', 'la pareja', 'cache'), (640, 110, 'y', '0 o 1', 'gpu')]:
        b.append(box(x, 36, w, 52, head, sub, layer))
    b.append(text(20, 116, 'el ranker ve las diez features; y sirve para entrenar y medir; qid, para agrupar', 'dg-small'))
    return svg(f, 770, 130, 'La estructura de una fila',
               'Una fila tiene las claves qid, userId y movieId; las features de película, empezando por pos_cand; las cuatro de la persona; la afinidad de la pareja; y la etiqueta y.', '\\n'.join(b))


add(figure(fila_fig(), '<b>Figura ML05.E.</b> La estructura de datos de la guía.'))
add(W('python', 'reco/lote.py', 'Arma los dos conjuntos, los guarda y resume cada uno.', '<code>reco features</code>, <code>ranker.py</code>, <code>informe.py</code> y <code>fallas.py</code>.',
      'La partición y las películas.', 'Dos Parquet y dos líneas de JSON.', 'lote dfeatures',
      ['Dar a cada combinación de modo, conjunto, fuga y zona su propio archivo.', 'Armar consultas, features y etiquetas, y medir cuántos positivos quedaron entre los candidatos.',
       'Guardar cada conjunto e imprimir su resumen.', 'Cargarlo después, con un mensaje claro si falta.'],
      [('"""', [('def ruta', 'El sufijo evita que una corrida con fuga o con otra zona pise los archivos honestos.')]),
       ('def armar_conjunto', [('todo = pd.concat', 'Solo con <code>fuga</code> se juntan entrenamiento y prueba.'),
                               ('features.armar(train', 'Las features salen del entrenamiento, para los dos conjuntos.'),
                               ('techo = encontrados', 'Positivos que entraron entre los candidatos dividido por positivos totales, por consulta.')]),
       ('def guardar', [('to_parquet', 'Un archivo por conjunto.'),
                        ('def cargar', 'Sin el archivo, el error dice qué comando correr.')])]))
add(predict('ml05-p-lote'))
add(try_('uv run reco features', 'Dos líneas de JSON, una para <code>entrenar</code> y otra para <code>prueba</code>, con <code>consultas</code>, <code>filas</code>, <code>positivos</code>, <code>etiquetas</code>, <code>recall_de_candidatos</code> y <code>segundos</code>. <code>filas</code> es como mucho 200 por consulta: hasta 122 000 en entrenar, con 610 consultas. Anota <code>recall_de_candidatos</code> de prueba: es el techo de todo lo que sigue.'))
add(done(['El laboratorio descarga y parte los datos.', 'Cada consulta tiene sus 200 candidatos con diez features anteriores a t.', 'Las filas están en Parquet, con su etiqueta.'],
         'uv run python -c "from reco import lote; f = lote.cargar(\'por-usuario\', \'entrenar\'); print(f.shape); print(f.head())"',
         'La forma de la tabla y cinco filas con las columnas <code>qid</code>, <code>userId</code>, <code>movieId</code>, las diez features e <code>y</code>.'))

# ---------- hito 2
add(hito(2, 3, 180, 'Dos rankers, calibrados y medidos', 'El binario, LambdaMART, la curva isotónica y el informe contra la línea base.',
         [('paso-ranker', 'Los dos rankers'), ('paso-calibrar', 'La calibración'), ('paso-informe', 'El informe')]))

# ---------- paso 5
add(step('paso-ranker', 'Paso 5. Los dos rankers',
         step_map('ranker dfeatures dmodelos', 'Las filas de entrenamiento.', '<code>binario.txt</code>, <code>lambdamart.txt</code> y la importancia de cada feature.',
                  'El orden deja de ser el de popularidad.', '<a href="#ae-lambdamart">Aprender a ordenar</a>', 'unos 45 min'), ''))
add('<p>Las mismas filas, dos objetivos. Antes de entrenar se aparta el 20&#8239;% de las <b>consultas</b>, no de las filas, para calibrar: con 610 consultas son 122 apartadas y 488 para ajustar.</p>\n')


def grupos_fig():
    f = 'fml05g'
    b = []
    b.append(text(20, 24, 'la columna qid, fila por fila', 'dg-group'))
    for i, q in enumerate(['5', '5', '7', '7', '7', '9']):
        x = 20 + i * 100
        layer = {'5': 'client', '7': 'service', '9': 'db'}[q]
        b.append(f'<rect class="dg-layer" style="--c: var(--l-{layer})" x="{x}" y="36" width="92" height="36" rx="6"/>')
        b.append(text(x + 46, 59, q, 'dg-small dg-mono', 'middle'))
    for x, w, n in [(20, 192, '2'), (220, 292, '3'), (520, 92, '1')]:
        b.append(f'<rect class="dg-box" x="{x}" y="100" width="{w}" height="36" rx="6"/>')
        b.append(text(x + w / 2, 123, n, 'dg-small dg-mono', 'middle'))
        b.append(edge(f, f'M{x + w / 2:g} 74 V98'))
    b.append(text(20, 164, 'group = [2, 3, 1]: LightGBM corta la tabla en esos tamaños y compara solo dentro de cada corte', 'dg-small'))
    return svg(f, 770, 178, 'Los grupos de LambdaMART',
               'Seis filas con qid 5, 5, 7, 7, 7 y 9. Los grupos son los tamaños de cada tramo: 2, 3 y 1.', '\n'.join(b))


add(figure(grupos_fig(), '<b>Figura ML05.13.</b> Los grupos de <code>test_grupos_cuenta_tramos_contiguos</code>.'))
add(W('python', 'reco/ranker.py', 'Entrena, guarda y carga los dos rankers.', '<code>reco entrenar</code>, <code>informe.py</code>, <code>fallas.py</code> y la API.',
      'Las filas de entrenamiento.', 'Dos modelos en texto y la curva de calibración.', 'ranker dmodelos',
      ['Contar el tamaño de cada consulta y exigir que venga junta.', 'Apartar consultas enteras para calibrar.',
       'Entrenar el binario con todas las filas, y LambdaMART solo con las consultas que tienen algún positivo.',
       'Puntuar, medir la importancia de cada feature, guardar y cargar.', 'Al guardar el binario, ajustar la curva con las consultas apartadas.'],
      [('"""', [('def grupos', 'La función que la falla 3 se salta.'),
                ('inicios = np.r_', 'Las posiciones donde cambia el <code>qid</code>.'),
                ('raise ValueError', 'Si una consulta aparece en dos tramos, se frena: LightGBM no lo haría.')]),
       ('def separar', [('rng.choice', 'Se sortean <code>qid</code>, con semilla.'),
                        ('def con_positivos', 'Una lista sin positivos no tiene pares que comparar.')]),
       ('def entrenar', [('objective="binary"', 'Cada fila sola: la salida es una probabilidad.'),
                         ('objective="lambdarank"', 'LambdaMART en LightGBM se llama <code>lambdarank</code> y recibe <code>group</code>.'),
                         ('def puntuar', 'La suma de los árboles; con el binario, ya pasada por la sigmoide.')]),
       ('def importancia', [('importance_type="gain"', 'Cuánto bajó la pérdida gracias a cada feature, como fracción del total. Es la primera pista de una fuga.'),
                            ('def cargar', 'El <code>Booster</code> se carga desde texto, sin pickle.')]),
       ('def guardar', [('ajuste, aparte = separar', '80&#8239;% de las consultas para los árboles, 20&#8239;% para la curva.'),
                        ('calibrar.guardar', 'Solo el binario honesto: LambdaMART no da probabilidades.')])]))
add(predict('ml05-p-ranker'))
add(try_('uv run reco entrenar', '<code>consultas: … para ajustar, … para calibrar</code>, y por cada ranker <code>== binario: 200 árboles en …</code> con las diez features ordenadas por su ganancia, que suman 1. Al final, <code>curva isotónica con … puntos</code>. Este comando importa <code>calibrar.py</code>, del paso 6: escríbelo antes de correrlo. Anota qué features quedan arriba en cada ranker.'))
add(errs([('ValueError: una consulta aparece en dos tramos: ordena las filas por qid antes de entrenar', 'algo reordenó las filas. El SQL las devuelve por <code>qid</code>: revisa que no hayas hecho <code>sample</code> ni <code>sort_values</code> por otra columna.'),
          ('FileNotFoundError: falta datos/features/por-usuario/entrenar.parquet: corre uv run reco features', 'haz el paso 4.')]))

# ---------- paso 6
add(step('paso-calibrar', 'Paso 6. La calibración',
         step_map('calibrar dmodelos', 'Las probabilidades del binario sobre las consultas apartadas.', '<code>modelos/por-usuario/isotonica.json</code>.',
                  'El número que devuelve el binario pasa a significar una frecuencia.', '<a href="#ae-calibracion">Calibración</a>', 'unos 25 min'), ''))
add('<p>La curva se guarda como dos listas de números en JSON y se aplica con <code>np.interp</code>. No hace falta cargar scikit-learn al servir, ni deserializar un pickle, que puede ejecutar código.</p>\n')
add(figure(flow('fml05k', 'De la probabilidad cruda a la calibrada',
                'Cuatro cajas: el binario puntúa las consultas apartadas; la isotónica aprende la curva; la curva se guarda en JSON; al medir o servir, np.interp la aplica.',
                [('Puntajes', 'consultas apartadas'), ('Isotónica', 'nunca baja'), ('isotonica.json', 'x e y'), ('np.interp', 'al usar')], 'gpu'),
              '<b>Figura ML05.14.</b> El viaje de la curva. Las consultas apartadas no vieron ningún árbol.'))
add(W('python', 'reco/calibrar.py', 'Ajusta, guarda y aplica la curva, y mide la calibración.', '<code>ranker.py</code>, <code>informe.py</code> y la API.',
      'Probabilidades y resultados.', 'La curva, el log loss, el ECE y la tabla de fiabilidad.', 'calibrar dmodelos',
      ['Ajustar una isotónica y quedarse con sus puntos de quiebre.', 'Aplicarla interpolando.', 'Calcular log loss, ECE y la tabla por cubetas.', 'Guardar y cargar la curva en JSON.'],
      [('"""', [('IsotonicRegression(', 'Creciente, entre 0 y 1; fuera del rango visto, se queda en el extremo.'),
                ('iso.X_thresholds_', 'Los puntos donde la curva cambia: es todo el modelo.'),
                ('np.interp', 'Interpolación lineal entre esos puntos.')]),
       ('def log_loss', [('np.clip', 'Sin el recorte, un 1.0 predicho y errado daría infinito.'),
                         ('def _cubetas', 'La cubeta de 0.95 es la 9; la de 1.0 también.'),
                         ('total += m.mean()', 'El peso de la cubeta es su fracción de filas.')]),
       ('def fiabilidad', [('groupby("cubeta")', 'Por cubeta: cuántas filas, qué se predijo y qué pasó.'),
                           ('def guardar', 'El JSON vive junto a los modelos, con la misma partición.')])]))
add(predict('ml05-p-calibrar'))
add(try_('uv run pytest -q tests/test_calibrar.py', '<code>4 passed</code>. El archivo está en <a href="#comprueba-pruebas">Las pruebas</a>; una de ellas comprueba que la curva guardada da lo mismo que scikit-learn. Ahora sí, corre <code>uv run reco entrenar</code>.'))

# ---------- paso 7
add(step('paso-informe', 'Paso 7. El informe contra la línea base',
         step_map('informe dinforme ranker calibrar', 'Las filas de prueba, los dos modelos y la curva.', '<code>ranking.csv</code> y <code>calibracion.csv</code>.',
                  'Por primera vez sabes si el ranker vale lo que cuesta.', f'<a href="{M46}#metricas-k">NDCG en las primeras k (M46)</a>', 'unos 45 min'), ''))
add('<p>Cuatro filas, las mismas personas en todas. <code>conteo (ML01)</code> es la vara. <code>candidatos en su orden</code> muestra los 200 candidatos sin reordenar. Las otras dos son los rankers. Las columnas <code>vs_</code> son la diferencia contra el conteo, persona por persona, con su intervalo (<a href="' + ML1 + '#ae-pareada">ML01</a>).</p>\n')
add(figure(compare('fml05v', 'Las dos referencias no son lo mismo',
                   'Dos columnas: el conteo de ML01 usa todo el entrenamiento; los candidatos en su orden usan solo lo anterior a t.',
                   ['popular en todo el entrenamiento', 'usa eventos posteriores a t', 'de otras personas', 'es la línea base de ML01, tal cual'],
                   ['popular hasta t, sin lo visto', 'no usa nada posterior', 'mismos candidatos que los rankers', 'la comparación limpia del re-orden'],
                   'conteo (ML01)', 'candidatos en su orden', bad_left=False),
              '<b>Figura ML05.15.</b> Con la partición por usuario, el conteo de ML01 ve un poco del futuro de cada consulta. Favorece a la línea base, así que ganarle es más difícil, no más fácil.'))
add(W('python', 'reco/informe.py', 'Ordena de cuatro maneras, mide cada una y compara la calibración antes y después.', '<code>reco informe</code>, <code>reco ranking</code> y <code>fallas.py</code>.',
      'Las filas de prueba, los modelos y la partición.', 'Tablas en la terminal y dos CSV.', 'informe dinforme',
      ['Cortar los k mejores de cada consulta, desempatando por el orden de los candidatos.', 'Medir NDCG y recall por persona contra sus positivos de prueba.',
       'Calcular media, intervalo y diferencia contra el conteo.', 'Comparar la calibración del binario antes y después.', 'Imprimir y guardar.'],
      [('"""', [('ascending=[True, False, True]', 'A igual puntaje gana el candidato más popular: el orden es siempre el mismo.')]),
       ('def por_consulta', [('lista = ls.get', 'Una consulta sin candidatos cuenta como lista vacía, no se saltea.'),
                             ('metricas.ndcg_at_k', 'Las métricas de ML00, sin cambios: el denominador incluye los positivos que no eran candidatos.')]),
       ('def medir_modelos', [('"candidatos en su orden"', 'Menos la posición: el primero tiene el puntaje más alto.'),
                              ('def base_conteo', 'La línea base, medida con el evaluador de ML00 y el mismo k.')]),
       ('def calibracion', [('calibrar.aplicar', 'La curva se aplica a las probabilidades de prueba, que no se usaron para ajustarla.')]),
       ('def informe', [('pd.DataFrame([fila(', 'La fila del conteo se compara consigo misma: tiene que dar cero.'),
                        ('to_csv', 'Los dos CSV, para anotar y comparar corridas.')])]))
add(predict('ml05-p-informe'))
add(try_('''uv run reco informe
uv run reco ranking 1''', 'El informe empieza con <code>== por-usuario, … usuarios de prueba, 200 candidatos, k = 10</code> y sigue con las cuatro filas, las dos tablas de fiabilidad y una tabla con <code>log_loss</code>, <code>ece</code> y <code>media</code>. En la fila del conteo, <code>vs_conteo</code> es 0. <code>ranking 1</code> muestra diez películas con sus features, su puntaje y si eran positivas (<code>y</code>).'))
add(errs([('FileNotFoundError: falta datos/modelos/por-usuario/binario.txt: corre uv run reco entrenar', 'haz los pasos 5 y 6.')]))
add(done(['Dos rankers entrenados sobre las mismas filas.', 'La curva isotónica guardada.', 'El informe con los cuatro órdenes y la calibración.'],
         'uv run reco informe', 'Las cuatro filas. Anota las de <code>binario</code> y <code>lambdamart</code> con sus intervalos en la tabla de <a href="#comprueba-informe">El informe</a>.'))

# ---------- hito 3
add(hito(3, 3, 60, 'Servir el orden', 'Una API que arma las features en el momento con la misma función del lote.', [('paso-api', 'La API de ranking')]))

# ---------- paso 8
add(step('paso-api', 'Paso 8. La API de ranking',
         step_map('api curl memoria dmodelos parquet', 'El entrenamiento, las películas y un modelo.', 'Una API en <code>127.0.0.1:8000</code> con dos rutas.',
                  'El ranker responde por HTTP, con features calculadas en cada request.', '<a href="#ae-skew">El mismo cálculo dos veces</a>', 'unos 45 min'), ''))
add('<p>La API no tiene sus propias features: llama a <code>features.armar</code> con una sola consulta. Es más lento que leerlas de un almacén, y a cambio no puede haber dos definiciones.</p>\n')
add(figure(flow('fml05a', 'Una request de ranking',
                'Cuatro cajas: llega la request con usuario e instante; features.armar calcula los candidatos; el booster los puntúa; se cortan los k primeros y se responde.',
                [('GET', 'usuario, k, en'), ('features.armar', 'una consulta'), ('booster', '200 puntajes'), ('Respuesta', 'los k primeros')]),
              '<b>Figura ML05.16.</b> Lo que pasa en cada request.'))
add(W('python', 'reco/api.py', 'Sirve el ranking y el estado.', '<code>reco servir</code> y las pruebas.',
      'Un usuario, un k y un instante.', 'JSON con las películas en orden.', 'api memoria curl',
      ['Guardar en un objeto los eventos, las películas y la forma de puntuar.', 'Cargarlo una vez, con el modelo que diga <code>RECO_RANKER</code>.',
       'Declarar los límites de k y llevar el instante pedido a UTC.', 'Armar las features, puntuar, ordenar y responder.'],
      [('"""', [('app = FastAPI', 'La aplicación que levanta uvicorn.')]),
       ('class Servicio', [('self.ahora =', 'El «ahora» del laboratorio: un segundo después del último evento, porque los datos terminan en 2018.'),
                           ('def filas', 'Una consulta de una fila, con la misma función del lote y la zona del servicio.')]),
       ('@lru_cache', [('@lru_cache', 'La primera request carga; las demás reutilizan.'),
                       ('status_code=503', 'Sin modelo, la API responde 503 con el comando que falta.'),
                       ('if tipo == "binario"', 'Solo el binario tiene probabilidad, y se entrega calibrada.'),
                       ('train, _ = partir.cargar', 'Los eventos que la API conoce son los del entrenamiento.')]),
       ('Srv = Annotated', [('K = Annotated', 'FastAPI rechaza con 422 un k fuera de 1 a 50.'),
                            ('def a_utc', 'Un instante con zona se convierte a UTC; sin zona, se toma como UTC.'),
                            ('def salud', 'Qué se está sirviendo y con qué datos.')]),
       ('@app.get("/v1/usuarios', [('if filas.empty', 'Antes del primer evento no hay películas populares: 404.'),
                                   ('sort_values(["puntaje", "pos_cand"]', 'El mismo desempate que el informe.'),
                                   ('"ms": round', 'El tiempo de armar y puntuar, para que lo veas.')])]))
add(predict('ml05-p-api'))
add(try_('''uv run reco servir
# en otra terminal
curl -s "http://127.0.0.1:8000/v1/usuarios/1/ranking?k=3"
curl -s "http://127.0.0.1:8000/salud"''', 'Un JSON con tres películas, <code>ranker: "lambdamart"</code>, <code>probabilidad: null</code>, <code>candidatos: 200</code> y los milisegundos. <code>historia</code> es cuántas calificaciones de la persona 1 hay en el entrenamiento. Con <code>RECO_RANKER=binario uv run reco servir</code>, cada película trae su probabilidad.'))
add(errs([('{"detail": "falta datos/modelos/por-usuario/lambdamart.txt: corre uv run reco entrenar"}', 'haz el paso 5.'),
          ('[Errno 98] … address already in use', 'el puerto 8000 está ocupado: usa <code>--puerto 8001</code>. En Windows el error es <code>[WinError 10048]</code>.')]))
add(done(['La API ordena con features calculadas en el momento.', 'Las mismas funciones sirven al lote y al servicio.', 'Un instante con zona se convierte antes de calcular.'],
         'curl -s "http://127.0.0.1:8000/v1/usuarios/1/ranking?k=5"', 'Cinco películas ordenadas, cada una con su <code>puntaje</code> y su <code>pos_cand</code>: compara los dos órdenes.'))
