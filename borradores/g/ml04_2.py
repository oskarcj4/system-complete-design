# ML04, parte 2: endpoints, dependencias, infraestructura y el paso a paso en tres hitos.


def W(lang, path, que, quien, entra, sale, where, pseudo, plan):
    return Walk(lang, path, que, quien, entra, sale, where, pseudo).from_file(rd(path), plan).html()


# ---------------------------------------------------------------- endpoints
add('<h2 id="endpoints">Los endpoints</h2>\n')
add('<p>Como en las guías anteriores, hay comandos y una API. Todos los comandos que reciben <code>--modo</code> usan <code>por-usuario</code> si no dices otra cosa, y los que reciben <code>--modelo</code> usan <code>torres</code>:</p>\n')
add(table(['Comando', 'Qué hace'], [
    ['<code>uv run reco descargar</code>, <code>convertir</code>, <code>partir</code> y <code>azar</code>', 'Los del laboratorio de ML00, sin cambios. <code>azar</code> mide con k = 100.'],
    ['<code>uv run reco texto</code>', 'Opcional. Le pide a Ollama un vector por película a partir de su título y sus géneros, y lo guarda en <code>datos/texto/peliculas.npz</code>.'],
    ['<code>uv run reco entrenar</code>', 'Entrena las dos torres y guarda el modelo y los vectores en <code>datos/modelos/&lt;modo&gt;/</code>. Opciones: <code>--sin-logq</code> (sin la corrección por frecuencia) y <code>--texto</code> (con el vector de texto).'],
    ['<code>uv run reco indexar</code>', 'Construye la búsqueda exacta, HNSW e IVF-PQ con los vectores de un modelo, las guarda en <code>datos/indices/</code> y mide cada una contra la exacta.'],
    ['<code>uv run reco pgvector</code>', 'Carga los vectores en PostgreSQL, construye su HNSW y lo mide con tres valores de <code>hnsw.ef_search</code>.'],
    ['<code>uv run reco candidatos 1</code>', 'Imprime los candidatos del usuario 1. Opciones: <code>--indice</code> (<code>hnsw</code> por defecto), <code>--k</code> (20) y <code>--solo-stock</code>.'],
    ['<code>uv run reco informe</code>', 'Mide el azar, el conteo, cada modelo entrenado con la búsqueda exacta y el modelo de <code>--modelo</code> con HNSW e IVF-PQ, con recall@100 e intervalos.'],
    ['<code>uv run reco servir</code>', 'Levanta la API en <code>127.0.0.1</code>, en el puerto 8000 o el de <code>--puerto</code>.'],
    ['<code>uv run python fallas.py viejo</code>, <code>filtro</code> o <code>logq</code>', 'Provoca una de las tres fallas de datos.'],
    ['<code>uv run pytest</code>', 'Las 34 pruebas, sin red, sin la base y sin los datos.'],
]))
add(f'<p>Y la API {REF}, con tres rutas. Los candidatos son un <code>GET</code> porque pedirlos no cambia nada (<a href="../modules/m02-apis.html#metodos">M02</a>); agregar una película es un <code>POST</code> porque sí cambia algo: el índice en memoria.</p>\n')
add('''<div class="endpoint">
  <div class="ep-head"><span class="ep-method" data-m="GET">GET</span><code class="ep-path">/v1/usuarios/{user_id}/candidatos</code></div>
  <p class="ep-desc">Los candidatos de una persona: su vector contra el índice de <code>RECO_INDICE</code> (HNSW por defecto), sin lo que ya vio. Dos parámetros opcionales: <code>k</code>, de 1 a 500, por defecto 100, y <code>solo_stock</code>, por defecto <code>false</code>.</p>
  <div class="ep-body">
    <p class="ep-sec">Request</p>
<pre data-lang="http"><code>GET /v1/usuarios/1/candidatos?k=2 HTTP/1.1
Host: 127.0.0.1:8000</code></pre>
    <p class="ep-sec">Respuesta 200, con los datos de juguete de <code>tests/test_api.py</code></p>
<pre data-lang="json"><code>{
  "fuente": "indice",
  "version": "prueba",
  "k": 2,
  "solo_stock": false,
  "devueltos": 2,
  "ms": …,
  "items": [
    {"movieId": 20, "titulo": "B", "puntaje": 0.9, "en_stock": false},
    {"movieId": 40, "titulo": "D", "puntaje": 0.5, "en_stock": true}
  ]
}</code></pre>
    <p class="ep-sec">Códigos de respuesta</p>
    <ul class="ep-responses">
      <li><span class="st st--2xx">200</span><span>Los candidatos. <code>fuente</code> es <code>indice</code> o <code>popular</code>, cuando la persona no tiene vector; en ese caso <code>puntaje</code> y <code>en_stock</code> son <code>null</code>. <code>devueltos</code> puede ser menor que <code>k</code> si el índice no encontró suficientes. <code>version</code> es el modelo y el índice.</span></li>
      <li><span class="st st--4xx">422</span><span>Un <code>k</code> fuera de 1 a 500 o un <code>user_id</code> que no es un número. Lo responde FastAPI antes de llamar a la función.</span></li>
      <li><span class="st st--5xx">503</span><span>Falta el modelo: <code>{"detail": "falta datos/modelos/por-usuario/torres.pt: corre uv run reco entrenar"}</code>.</span></li>
    </ul>
  </div>
</div>
<div class="endpoint">
  <div class="ep-head"><span class="ep-method" data-m="POST">POST</span><code class="ep-path">/v1/peliculas</code></div>
  <p class="ep-desc">Agrega una película al índice en memoria, con el vector que le da la torre de ítem a partir de sus géneros (y de su título, si el modelo usa texto). No reconstruye nada y no guarda nada en disco.</p>
  <div class="ep-body">
    <p class="ep-sec">Request</p>
<pre data-lang="http"><code>POST /v1/peliculas HTTP/1.1
Host: 127.0.0.1:8000
Content-Type: application/json

{"movieId": 50, "titulo": "E", "generos": ["Drama"]}</code></pre>
    <p class="ep-sec">Respuesta 201, con los mismos datos de juguete</p>
<pre data-lang="json"><code>{"movieId": 50, "posicion": 4, "vectores": 5}</code></pre>
    <p class="ep-sec">Códigos de respuesta</p>
    <ul class="ep-responses">
      <li><span class="st st--2xx">201</span><span>La película entró. <code>posicion</code> es su lugar en el índice y <code>vectores</code>, cuántos tiene ahora.</span></li>
      <li><span class="st st--4xx">409</span><span>Ese <code>movieId</code> ya está en el índice: <code>{"detail": "la película 50 ya está en el índice"}</code>.</span></li>
      <li><span class="st st--4xx">422</span><span>Un género que el modelo no conoce (<code>{"detail": "géneros que el modelo no conoce: ['Western']"}</code>), un <code>movieId</code> menor que 1, un título vacío o de más de 200 caracteres, o una lista de géneros vacía o de más de 10.</span></li>
      <li><span class="st st--5xx">503</span><span>Falta el modelo, como arriba.</span></li>
    </ul>
  </div>
</div>
<div class="endpoint">
  <div class="ep-head"><span class="ep-method" data-m="GET">GET</span><code class="ep-path">/salud</code></div>
  <p class="ep-desc">Si la API está viva, qué modelo e índice sirve y cuántos vectores tiene el índice. La primera vez carga todo.</p>
  <div class="ep-body">
    <p class="ep-sec">Respuesta 200</p>
<pre data-lang="json"><code>{"api": "ok", "version": "torres-hnsw", "vectores": …}</code></pre>
    <p class="ep-sec">Códigos de respuesta</p>
    <ul class="ep-responses">
      <li><span class="st st--2xx">200</span><span>La API, el modelo y el índice están listos.</span></li>
      <li><span class="st st--5xx">503</span><span>Falta el modelo.</span></li>
    </ul>
  </div>
</div>
''')
add('<p>Los valores de <code>ms</code> y de <code>vectores</code> dependen de tu máquina y de tus datos, y por eso no se muestran: los ves en el <a href="#paso-api">paso 8</a>. Los puntajes de los ejemplos salen de multiplicar los vectores de juguete a mano: el usuario 1 es <code>[1, 0]</code> y la película 20 es <code>[0.9, 0.1]</code>, así que su puntaje es 0.9.</p>\n')

# ---------------------------------------------------------------- dependencias
add('<h2 id="dependencias">Dependencias</h2>\n')
add(table(['Dependencia', 'Para qué'], [
    ['<code>numpy</code> 2.5.5', 'Los vectores que se guardan y se pasan a FAISS y a PostgreSQL.'],
    ['<code>pandas</code> 3.1.1', 'La partición, los ejemplos y el informe como tablas.'],
    ['<code>pyarrow</code> 26.0.1', 'Leer y escribir Parquet.'],
    ['<code>torch</code> 2.15.0', 'Las dos torres: las capas, la pérdida, los gradientes y Adam. En Linux y Windows, la versión para CPU.'],
    ['<code>faiss-cpu</code> 1.16.0', 'Los tres índices de vecinos y los filtros durante la búsqueda.'],
    ['<code>psycopg[binary]</code> 3.3.9', 'El cliente de PostgreSQL, con su librería de C incluida.'],
    ['<code>pgvector</code> 0.5.1', 'Le enseña a psycopg a mandar y recibir columnas <code>vector</code> como arreglos de numpy.'],
    ['<code>fastapi</code> 0.165.0', 'La API: rutas, validación y dependencias.'],
    ['<code>uvicorn</code> 0.54.0', 'El servidor HTTP que corre la app.'],
    ['<code>pytest</code> 9.2.0, <code>hypothesis</code> 6.170.17 y <code>httpx</code> 0.29.0 (grupo <code>dev</code>)', 'Las pruebas; <code>httpx</code> lo usa el <code>TestClient</code>.'],
]))
add(f'<p>Las versiones se verificaron en PyPI el 29 de noviembre de 2026 {DOC}. Comparado con ML03, salen <code>scipy</code>, <code>implicit</code> y <code>threadpoolctl</code>, y entran PyTorch, FAISS y el cliente de PostgreSQL con su adaptador de vectores.</p>\n')
add(W('toml', 'pyproject.toml', 'Declara el proyecto, sus dependencias exactas, de dónde sale PyTorch y el comando <code>reco</code>.', '<code>uv sync</code> y <code>uv run</code>.',
      'Nada: lo escribes una vez.', 'Un entorno con Python 3.13 y nueve paquetes, y el comando <code>reco</code>.', 'terminal cli',
      ['Nombrar el proyecto y pedir Python 3.13 o más nuevo.', 'Listar las dependencias con su versión exacta, y las de prueba en el grupo <code>dev</code>.',
       'Declarar el índice de paquetes de PyTorch para CPU y decir que <code>torch</code> sale de ahí en Linux y Windows.',
       'Crear el comando <code>reco</code> y decir dónde están el paquete y las pruebas, como en ML00.'],
      [('[project]', [('"torch==', 'PyTorch. El número es el mismo en los dos índices; lo que cambia es el archivo que baja.'),
                      ('"faiss-cpu==', 'FAISS sin GPU, con ruedas para Python 3.13.'),
                      ('"psycopg[binary]', '<code>[binary]</code> trae la librería de C de PostgreSQL dentro del paquete: no hace falta instalar nada más.'),
                      ('"pgvector==', 'El adaptador para Python; la extensión de PostgreSQL va en la imagen de Docker.'),
                      ('dev = ', 'Las pruebas, separadas: <code>uv sync</code> las instala, pero no van a producción.')]),
       ('[project.scripts]', [('[[tool.uv.index]]', 'Un índice de paquetes con nombre, además de PyPI.'),
                              ('explicit = true', 'uv solo lo usa para los paquetes que lo piden por nombre: el resto sigue saliendo de PyPI.'),
                              ('marker = ', 'Solo en Linux y Windows; en macOS, <code>torch</code> sale de PyPI, donde ya es la versión para CPU.'),
                              ('[build-system]', 'Lo de abajo es igual que en ML00: hatchling empaqueta <code>reco</code> y pytest busca en <code>tests/</code>.')])]))
add(try_('uv sync', 'uv crea <code>.venv</code>, instala Python 3.13 si no lo tienes y termina con la lista de paquetes instalados. En Linux y Windows, <code>torch</code> aparece con <code>+cpu</code> en la versión. La primera vez tarda: PyTorch es el paquete más grande de la guía.'))
add(errs([('No solution found when resolving dependencies', 'revisa que copiaste las versiones tal cual y que tu Python es de 64 bits; <code>faiss-cpu</code> no publica ruedas de 32 bits.'),
          ('torch baja varios gigabytes de librerías de CUDA', 'falta el bloque <code>[tool.uv.sources]</code>, o el marcador no coincide con tu sistema. Bórralo, cópialo de nuevo y corre <code>uv sync</code>.')]))

# ---------------------------------------------------------------- infraestructura
add('<h2 id="infraestructura">La infraestructura</h2>\n')
add('<p>Un proyecto de Python, una carpeta de datos y un contenedor de PostgreSQL, que solo hace falta en el paso 6. Así queda cuando termines:</p>\n')
add(code('bash', '''ml04-dos-torres/
├── .python-version, .gitignore, pyproject.toml
├── compose.yaml          PostgreSQL 18 con pgvector
├── db/init.sql           crea la extensión, una vez
├── fallas.py             las fallas: viejo, filtro y logq
├── reco/
│   ├── __init__.py
│   ├── config.py         rutas, constantes y perillas
│   ├── cli.py            los once comandos
│   ├── descargar.py, convertir.py, partir.py,
│   │   metricas.py, evaluar.py, azar.py     el laboratorio de ML00
│   ├── popular.py        el conteo de ML01
│   ├── bootstrap.py      los intervalos de ML01
│   ├── catalogo.py       un número por película, géneros y stock
│   ├── ejemplos.py       pares de historia y película
│   ├── torres.py         el modelo, la pérdida y el entrenamiento
│   ├── texto.py          opcional: vectores de texto con Ollama
│   ├── indices.py        exacta, HNSW e IVF-PQ con FAISS
│   ├── recuperar.py      candidatos con un índice
│   ├── pg.py             el mismo índice en pgvector
│   ├── informe.py        índices, pgvector y recall@100
│   └── api.py            GET candidatos y POST películas
├── tests/
│   ├── test_metricas.py, test_partir.py, test_evaluar.py   de ML00
│   ├── test_bootstrap.py                                   de ML01
│   ├── test_torres.py, test_catalogo.py
│   ├── test_indices.py
│   └── test_api.py
└── datos/                la crean los comandos; no va al repositorio
    ├── crudo/, parquet/, particion/     como en ML00
    ├── texto/            opcional
    ├── modelos/          .pt, .npz y .json por modo y modelo
    ├── indices/          un .faiss por modelo e índice
    └── informe/          un CSV por corrida'''))
add(f'<p><code>.python-version</code> y <code>.gitignore</code> son los de <a href="{ML0}#infraestructura">ML00</a>, sin cambios:</p>\n')
add(code('bash', '3.13', '.python-version'))
add(code('bash', rd('.gitignore').strip('\n'), '.gitignore'))
add(whole('python', 'reco/__init__.py', rd('reco/__init__.py'), 'Convierte la carpeta <code>reco</code> en un paquete.',
          'Python, hatchling y todos los demás archivos.', 'Nada.', 'Un paquete con una línea de descripción.', 'cli'))
add(f'<p>PostgreSQL corre en Docker con la imagen oficial de pgvector, que ya trae la extensión compilada {DOC}. La versión 0.8 es la primera con el escaneo iterativo, que usa la falla 3.</p>\n')
add(W('yaml', 'compose.yaml', 'Levanta PostgreSQL 18 con pgvector 0.8.7, escuchando solo en tu máquina.', '<code>docker compose up -d</code>, en el paso 6.',
      'El archivo <code>db/init.sql</code>.', 'Una base <code>reco</code> en <code>127.0.0.1:55440</code> con la extensión <code>vector</code> creada.', 'postgres',
      ['Nombrar el proyecto de Compose.', 'Usar la imagen de pgvector con PostgreSQL 18, con un usuario, una contraseña y una base de laboratorio.',
       'Publicar el puerto solo en <code>127.0.0.1</code>.', 'Montar el script de inicio y un volumen para los datos.', 'Decir cuándo la base está lista.'],
      [('name:', [('image: pgvector', 'La imagen con la versión de pgvector y la de PostgreSQL en la etiqueta. <code>trixie</code> es la versión de Debian de la base.'),
                  ('ports:', 'Un puerto alto, para no chocar con un PostgreSQL que ya tengas en el 5432.'),
                  ('volumes:', 'Lo que hay en <code>docker-entrypoint-initdb.d</code> corre solo la primera vez, con el volumen vacío.'),
                  ('healthcheck', '<code>pg_isready</code> cada 2 segundos: Compose marca el servicio como <code>healthy</code> cuando responde.')])]))
add(whole('sql', 'db/init.sql', rd('db/init.sql'), 'Crea la extensión <code>vector</code> en la base <code>reco</code>.', 'PostgreSQL, al arrancar con el volumen vacío.',
          'Nada.', 'El tipo <code>vector</code>, sus operadores y el método de índice <code>hnsw</code>.', 'postgres'))
add('<p>La tabla no se crea aquí: la crea <code>reco pgvector</code>, porque su columna <code>vector(d)</code> necesita la dimensión del modelo, y el modelo todavía no existe.</p>\n')

# ---------------------------------------------------------------- paso a paso
add('<h2 id="paso-a-paso">Paso a paso</h2>\n')
add(hito(1, 3, 150, 'Un vector por persona y por película', 'El laboratorio, los ejemplos de entrenamiento y las dos torres entrenadas. Al final, <code>datos/modelos/por-usuario/torres.npz</code> tiene un vector por persona y otro por película.',
         [('paso-laboratorio', 'El laboratorio, como caja negra'), ('paso-catalogo', 'El catálogo y los ejemplos'), ('paso-entrenar', 'Entrenar las dos torres'),
          ('paso-texto', 'El vector de texto, opcional')]))

# ---------- paso 1
add(step('paso-laboratorio', 'Paso 1. El laboratorio de ML00 y ML01, como caja negra',
         step_map('laboratorio cli config crudo parquet particion', 'Un proyecto vacío, ya instalado.',
                  'Los datos descargados y partidos; <code>reco --help</code> con once comandos.',
                  'Desde aquí, todo se mide igual que en las guías anteriores.', '<a href="#ae-repaso">Lo que viene de las guías anteriores</a>', 'unos 25 min'), ''))
add('<p>Esta guía mide con el laboratorio de ML00 y compara con el conteo de ML01. Si hiciste alguna guía de la serie, copia sus archivos a este proyecto; si no, están completos en el <a href="#anexo-laboratorio">anexo</a>. No hace falta leerlos: esta guía solo usa lo que sale de la caja.</p>\n')


def caja():
    f = 'fml04n'
    b = []
    b.append(box(20, 60, 150, 56, 'GroupLens', 'ml-latest-small.zip', 'external'))
    b.append('<rect class="dg-frame" x="200" y="16" width="360" height="236" rx="8"/>')
    b.append(text(212, 34, 'el laboratorio (anexo)', 'dg-group'))
    mods = [('descargar.py', 'zip con MD5'), ('convertir.py', 'CSV a Parquet'), ('partir.py', 'train y test por tiempo'),
            ('metricas.py, evaluar.py', 'recall, NDCG, cobertura'), ('azar.py', 'el piso'), ('popular.py', 'el conteo de ML01'),
            ('bootstrap.py', 'intervalos de ML01'), ('tests/', 'dieciséis pruebas')]
    for k, (a, s) in enumerate(mods):
        x = 212 + (k % 2) * 172
        y = 46 + (k // 2) * 50
        b.append(f'<rect class="dg-layer" style="--c: var(--l-service)" x="{x}" y="{y}" width="164" height="40" rx="6"/>')
        b.append(text(x + 8, y + 17, a, 'dg-small'))
        b.append(text(x + 8, y + 32, s, 'dg-tiny'))
    b.append(edge(f, 'M170 88 H198'))
    b.append(edge(f, 'M560 134 H572'))
    for k, (a, s) in enumerate([('partir.cargar', 'train y test'), ('evaluar.por_usuario', 'una fila por usuario'),
                                ('evaluar.relevantes_de', 'los positivos de prueba'), ('popular.conteo', 'la línea base'),
                                ('popular.recomendador', 'el relleno'), ('bootstrap.diferencia', 'contra el conteo')]):
        y = 18 + k * 39
        b.append(f'<rect class="dg-box" x="576" y="{y}" width="184" height="33" rx="6"/>')
        b.append(text(584, y + 14, a, 'dg-tiny dg-mono'))
        b.append(text(584, y + 28, s, 'dg-tiny'))
    return svg(f, 770, 268, 'El laboratorio como caja negra',
               'A la izquierda, GroupLens. En el centro, el laboratorio: descargar, convertir, partir, metricas y evaluar, azar, popular, bootstrap y las pruebas. '
               'A la derecha, las seis funciones que usa esta guía: partir.cargar, evaluar.por_usuario, evaluar.relevantes_de, popular.conteo, popular.recomendador y bootstrap.diferencia.', '\n'.join(b))


add(figure(caja(), '<b>Figura ML04.L.</b> Lo que entra, los módulos y las seis funciones que esta guía llama. La matriz de ML00 no hace falta: las torres aprenden de los pares de historia y película.'))
add(table(['Archivo', 'Qué usa esta guía de él', 'En el anexo'], [
    ['<code>reco/descargar.py</code>, <code>convertir.py</code>', '<code>reco descargar</code> y <code>convertir</code>', '<a href="#anexo-datos">Los datos</a>'],
    ['<code>reco/partir.py</code>', '<code>partir.cargar(modo)</code> y <code>reco partir</code>', '<a href="#anexo-particion">La partición</a>'],
    ['<code>reco/metricas.py</code>, <code>evaluar.py</code>, <code>azar.py</code>, <code>bootstrap.py</code>', 'Medir una lista por usuario, el piso y los intervalos', '<a href="#anexo-medir">Medir</a>'],
    ['<code>tests/test_metricas.py</code>, <code>test_partir.py</code>, <code>test_evaluar.py</code>, <code>test_bootstrap.py</code>', 'Dieciséis pruebas que siguen valiendo', '<a href="#anexo-pruebas">Las pruebas</a>'],
]))
add('<p>Tres archivos cambian, y van completos aquí: <code>popular.py</code> (solo el conteo de ML01, el mismo de ML02 y ML03), <code>config.py</code> y <code>cli.py</code>.</p>\n')
add(whole('python', 'reco/popular.py', rd('reco/popular.py'), 'El conteo de ML01: cuántos positivos tiene cada película, y un recomendador que devuelve las más contadas que no viste.',
          '<code>informe.py</code> (la fila de referencia y el relleno), <code>recuperar.py</code>, <code>fallas.py</code> y la API.', 'El entrenamiento.', 'Una serie ordenada y una función con la firma del evaluador.', 'laboratorio'))
add(f'<p>Es el <a href="{ML1}#paso-popular">paso 2 de ML01</a> sin el decaimiento, la bayesiana ni el género. El desempate por <code>movieId</code> hace que dos corridas den la misma lista.</p>\n')
add(W('python', 'reco/config.py', 'Junta las rutas, las constantes y las perillas del modelo, los índices y la base.', 'Todos los módulos.',
      'Variables de entorno opcionales: <code>RECO_DATOS</code>, <code>RECO_UMBRAL</code>, <code>RECO_STOCK</code>, <code>RECO_PG</code>, <code>RECO_OLLAMA</code>, <code>RECO_MODELO</code> y <code>RECO_INDICE</code>.',
      'Constantes.', 'config',
      ['Decir dónde viven los datos y sus carpetas, con tres nuevas: modelos, índices y texto.', 'Copiar las constantes del laboratorio, con k = 100.',
       'Sumar las perillas de las torres, de HNSW y de IVF-PQ.', 'Sumar el stock, la conexión a PostgreSQL, Ollama y lo que sirve la API.'],
      [('"""', [('DATOS = Path', 'La raíz de los datos, que se puede mover con <code>RECO_DATOS</code>; las pruebas no la usan.'),
                ('INDICES = DATOS', '<code>indices/</code> y <code>texto/</code> son de esta guía.')]),
       ('URL_ZIP', [('URL_ZIP', 'La descarga de ML00, con su MD5.'),
                    ('K = 100', 'k es 100 y no 10: esta etapa entrega candidatos para que otra los ordene, y lo que importa es que lo bueno esté entre ellos.')]),
       ('TORRES = {', [('TORRES = {', '64 dimensiones, historias de 50 películas, lotes de 512, 10 épocas, tasa de Adam 0.003 y temperatura 0.05.'),
                       ('HNSW = {', 'm = 32 vecinos por nodo; efConstruction = 200 al construir y efSearch = 128 al buscar.'),
                       ('IVFPQ = {', '64 celdas, 8 miradas por consulta y 16 subvectores de 8 bits: 16 bytes por vector.'),
                       ('STOCK =', 'La fracción de películas con stock; la falla 3 la baja a 0.02 sin tocar este archivo.'),
                       ('PG_URL', 'La base del <code>compose.yaml</code>, con su contraseña de laboratorio.'),
                       ('OLLAMA =', 'Ollama y el modelo de texto, para el paso opcional.'),
                       ('MODELO_API', 'El modelo que sirve la API, elegido con el informe.'),
                       ('INDICE_API', 'Y el índice: HNSW, salvo que el informe diga otra cosa.')])]))
add(W('python', 'reco/cli.py', 'Define los once comandos <code>reco</code> y le pasa a cada uno sus opciones.', 'Tu terminal, con <code>uv run reco …</code>.',
      'Los argumentos de la línea de comandos.', 'Lo que imprima cada comando.', 'cli terminal',
      ['Escribir una función corta por comando que importa su módulo y lo llama.', 'Armar el analizador con un subcomando por función.',
       'Darles <code>--modo</code> a los que leen la partición, y <code>--modelo</code> a los que leen un modelo entrenado.', 'Leer los argumentos y llamar a la función del comando.'],
      [('"""', [('MODELOS =', 'Los cuatro modelos que puede dejar <code>reco entrenar</code>: con o sin corrección, con o sin texto.'),
                ('def _descargar', 'Cada comando importa su módulo adentro: <code>reco --help</code> arranca sin cargar PyTorch ni FAISS, que tardan.'),
                ('def _partir', 'Los del laboratorio, sin cambios.')]),
       ('def _azar', [('def _texto', 'El paso opcional.'), ('def _entrenar', 'Entrenar y guardar.'),
                      ('logq=not', 'La opción se llama <code>--sin-logq</code> para que lo normal sea entrenar con la corrección.')]),
       ('def _indexar', [('def _indexar', 'Tres comandos que viven en <code>informe.py</code>: indexar, pgvector e informe.'),
                         ('def _candidatos', 'Los candidatos de un usuario, impresos con títulos.'),
                         ('uvicorn.run', 'La API escucha solo en <code>127.0.0.1</code>.')]),
       ('def _comun', [('default="por-usuario"', '<code>por-usuario</code> por defecto: cada usuario tiene pasado y futuro.'),
                       ('choices=MODELOS', '<code>--modelo</code> solo acepta los cuatro nombres de arriba.'),
                       ('sub.add_parser("texto"', 'Tres comandos sin opciones.'),
                       ('"--sin-logq"', '<code>reco entrenar</code> tiene dos interruptores; los cuatro modelos son sus combinaciones.')]),
       ('for nombre, f, ayuda in [("indexar"', [('for nombre, f, ayuda in [("indexar"', 'Tres comandos que reciben <code>--modo</code> y <code>--modelo</code>.'),
                                               ('sub.add_parser("candidatos"', 'El usuario va como argumento posicional: <code>reco candidatos 1</code>.'),
                                               ('"--k", type=int, default=20', '20 para mirarlos en la terminal; la API y el informe usan 100.'),
                                               ('sub.add_parser("servir"', 'Servir no recibe <code>--modo</code>: la API usa la partición por usuario.'),
                                               ('a = p.parse_args', 'argparse valida las opciones y llama a la función del comando.')])]))
add(predict('ml04-p-laboratorio'))
add(try_('''uv run reco --help
uv run reco descargar
uv run reco convertir
uv run reco partir''', 'La ayuda lista los once comandos entre llaves. <code>descargar</code> imprime <code>datos en datos/crudo/ml-latest-small</code>; <code>partir</code>, sin <code>--modo</code>, escribe <code>datos/particion/por-usuario/</code>. Las salidas de cada comando están explicadas en el <a href="#anexo-laboratorio">anexo</a> y en ML00.'))
add(errs([('ModuleNotFoundError: No module named \'reco.descargar\'', 'falta copiar un archivo del laboratorio. La tabla de arriba dice cuáles son.'),
          ('FileNotFoundError: datos/particion/por-usuario/train.parquet', 'corre <code>uv run reco partir</code>; los demás comandos leen la partición.')]))

# ---------- paso 2
add(step('paso-catalogo', 'Paso 2. El catálogo y los ejemplos',
         step_map('catalogo particion parquet', 'La partición por usuario y las películas en Parquet.', 'Dos módulos: uno que numera las películas y otro que arma los pares de entrenamiento.',
                  'Hasta aquí, una persona era una fila de calificaciones; ahora es una secuencia de números en el orden en que le gustaron.', '<a href="#ae-torres">Las dos torres</a>', 'unos 25 min'), ''))
add('<p>Una red no entiende ids de MovieLens: necesita números de 1 a n para buscar en su tabla de embeddings, y un 0 para lo que no conoce. Este paso arma esa numeración, la tabla de géneros y el stock, y convierte los positivos de cada persona en ejemplos: lo que le gustó hasta un momento, y lo que eligió después.</p>\n')


def pares_fig():
    f = 'fml04e'
    b = []
    b.append(text(20, 26, 'los positivos del usuario 1, en orden de tiempo', 'dg-group'))
    for i, (m, n) in enumerate([('10', '1'), ('20', '2'), ('30', '3')]):
        x = 20 + i * 110
        b.append(f'<rect class="dg-layer" style="--c: var(--l-client)" x="{x}" y="40" width="96" height="44" rx="6"/>')
        b.append(text(x + 48, 60, f'movieId {m}', 'dg-small', 'middle'))
        b.append(text(x + 48, 76, f'número {n}', 'dg-tiny', 'middle'))
    b.append(text(360, 66, 'la 40 tiene 2.0: no es positiva', 'dg-tiny'))
    b.append(text(20, 122, 'los pares, con historias de largo 2', 'dg-group'))
    rows = [('[0, 1]', '2', 'antes de la 20 solo vio la 10'), ('[1, 2]', '3', 'antes de la 30, la 10 y la 20')]
    for i, (h, o, s) in enumerate(rows):
        y = 136 + i * 52
        b.append(f'<rect class="dg-box" x="20" y="{y}" width="160" height="40" rx="6"/>')
        b.append(text(100, y + 25, h, 'dg-small dg-mono', 'middle'))
        b.append(edge(f, f'M180 {y + 20} H226'))
        b.append(f'<rect class="dg-ok" x="230" y="{y}" width="80" height="40" rx="6"/>')
        b.append(text(270, y + 25, o, 'dg-small dg-mono', 'middle'))
        b.append(text(326, y + 25, s, 'dg-tiny'))
    b.append(text(560, 122, 'para servir', 'dg-group'))
    b.append(f'<rect class="dg-box" x="560" y="136" width="190" height="40" rx="6"/>')
    b.append(text(655, 161, '[2, 3]', 'dg-small dg-mono', 'middle'))
    b.append(text(560, 196, 'sus dos últimas: es la historia', 'dg-tiny'))
    b.append(text(560, 212, 'con la que se pide su lista', 'dg-tiny'))
    return svg(f, 770, 236, 'De positivos a pares de entrenamiento',
               'Arriba, tres positivos del usuario 1 en orden de tiempo: las películas 10, 20 y 30, con los números 1, 2 y 3. La 40 tiene 2.0 y no cuenta. '
               'Abajo, dos pares con historias de largo 2: [0, 1] lleva a 2, y [1, 2] lleva a 3. El primer positivo no tiene pasado y no da par. '
               'A la derecha, la historia con la que se sirve: [2, 3].', '\n'.join(b))


add(figure(pares_fig(), '<b>Figura ML04.10.</b> Los datos de <code>test_pares_en_orden_de_tiempo_y_sin_negativos</code>. Cada positivo se aprende solo con lo que vino antes: la misma idea de la partición por tiempo, ahora dentro del entrenamiento.'))
add(W('python', 'reco/catalogo.py', 'Numera las películas del entrenamiento, arma su tabla de géneros e inventa un stock estable.',
      '<code>torres.py</code>, <code>recuperar.py</code>, <code>informe.py</code>, <code>fallas.py</code> y la API.',
      'Las películas en Parquet y el entrenamiento.', 'Un objeto con la numeración y los géneros, y una función de stock.', 'catalogo',
      ['Ordenar las películas y darle un número de 1 a n a cada una de las que aparecen en el entrenamiento; las demás valen 0.',
       'Listar los géneros y recordar los de cada película.', 'Convertir ids en números, y películas en filas de géneros divididas por cuántos tienen.',
       'Armar la tabla de géneros por número, con la fila 0 en ceros.', 'Marcar el stock con una semilla fija sobre los ids ordenados.'],
      [('"""', [('self.peliculas =', 'Todas las películas, ordenadas por id: el orden de V.'),
                ('self.idx =', 'Solo las del entrenamiento tienen número, y empiezan en 1: el 0 queda para el relleno y lo desconocido.'),
                ('self.generos =', 'Los géneros de MovieLens, en orden alfabético: el orden de las columnas.'),
                ('self._generos_de', 'De cada id a sus géneros, para no buscar en la tabla cada vez.')]),
       ('def ids', [('self.idx.get(int(m), 0)', 'Una película nueva vale 0: la torre de ítem la ve solo por sus géneros.'),
                    ('x[i, self._col[g]]', 'Cada género vale 1 dividido por cuántos tiene: una película de dos géneros suma 1 igual que una de uno.'),
                    ('por_numero = sorted', 'Los ids en el orden de sus números, para que la fila i sea la del número i.'),
                    ('np.vstack', 'La fila 0 en ceros, para el relleno.')]),
       ('def en_stock', [('orden = np.sort', 'Ordenar antes de sortear: la misma película saca el mismo número sin importar en qué orden la pidas.'),
                         ('marca = dict', 'Del id a su marca, y la respuesta en el orden en que se pidió.')])]))
add(W('python', 'reco/ejemplos.py', 'Convierte los positivos de cada persona en pares de historia y película, y arma la historia con la que se sirve.',
      '<code>torres.py</code>.', 'El entrenamiento y la numeración del catálogo.', 'Dos arreglos de enteros para entrenar, y uno por persona para servir.', 'catalogo',
      ['Quedarse con los positivos y ordenarlos por persona y por tiempo.', 'Para cada positivo salvo el primero, guardar los anteriores (hasta 50, con ceros a la izquierda) y el positivo.',
       'Para servir, la historia de cada persona son sus últimos 50 positivos.'],
      [('"""', [('ultimos =', 'Los últimos <code>largo</code>; si <code>largo</code> es 0, ninguno.'),
                ('return [0] *', 'Ceros a la izquierda, para que todas las historias midan lo mismo y entren en un tensor.'),
                ('sort_values', 'Por persona, por tiempo y por id para los empates: dos corridas dan los mismos pares.')]),
       ('def pares', [('groupby("userId", sort=True)', 'Una persona por vez.'),
                      ('for t in range(1', 'Desde el segundo positivo: el primero no tiene pasado.'),
                      ('reshape(-1, largo)', 'Una fila por par. <code>reshape</code> hace que la forma sea correcta aunque no haya pares.'),
                      ('def historias_actuales', 'Lo que vio hasta el final del entrenamiento: con eso se calcula su vector para servir.'),
                      ('filas.append', 'Todos sus positivos, recortados a los últimos 50.')])]))
add(predict('ml04-p-pares'))
add(try_('''uv run python -c "from reco import partir, ejemplos, catalogo, config; import pandas as pd
train, _ = partir.cargar('por-usuario')
cat = catalogo.Catalogo(pd.read_parquet(config.PARQUET / 'peliculas.parquet'), train)
h, o = ejemplos.pares(ejemplos.positivos(train), cat.idx, 50)
print(cat.n_items, len(cat.generos), h.shape, o.shape)"''', 'Cuatro valores en una línea: las películas con número, los géneros distintos (ML00 convierte <code>(no genres listed)</code> en una lista vacía, así que esa etiqueta no cuenta), y las formas de los dos arreglos, <code>(N, 50)</code> y <code>(N,)</code> con el mismo N. Anota N: es la cantidad de ejemplos de entrenamiento.'))

# ---------- paso 3
add(step('paso-entrenar', 'Paso 3. Entrenar las dos torres',
         step_map('torres catalogo dmodelos', 'Los pares del paso 2.', 'Tres archivos por modelo en <code>datos/modelos/por-usuario/</code>: <code>torres.pt</code>, <code>torres.npz</code> y <code>torres.json</code>.',
                  'Cada persona y cada película tienen un vector de 64 números, en el mismo espacio.', '<a href="#ae-lote">Aprender con el lote</a>', 'unos 50 min'), ''))
add('<p>El archivo central de la guía: el modelo, la pérdida, el bucle de entrenamiento y lo que se guarda. Va con más detalle que los demás.</p>\n')
add(W('python', 'reco/torres.py', 'Define las dos torres y su pérdida, las entrena y guarda el modelo y los vectores.',
      '<code>reco entrenar</code>, <code>recuperar.py</code>, <code>informe.py</code>, <code>fallas.py</code> y la API.',
      'Los pares de entrenamiento, la tabla de géneros y, si quieres, los vectores de texto.', 'El modelo en un <code>.pt</code>, los vectores en un <code>.npz</code> y los datos de la corrida en un <code>.json</code>.', 'torres dmodelos',
      ['Declarar las capas de las dos torres.', 'Torre de usuario: promediar los embeddings de la historia sin contar los ceros, pasar por dos capas y normalizar.',
       'Torre de ítem: sumar el embedding del id, los géneros y el texto, pasar por dos capas y normalizar.',
       'Pérdida: productos entre todos los del lote, divididos por la temperatura, menos el logaritmo de la frecuencia, sin colisiones, y softmax contra la diagonal.',
       'Entrenar diez épocas con lotes al azar y Adam, imprimiendo la pérdida de cada una.', 'Calcular un vector por persona y uno por película, y guardar todo.'],
      [('"""', [('padding_idx=0)', 'El número 0 tiene un vector fijo en ceros que no se entrena: el relleno no suma nada.'),
                ('self.genero =', 'De una columna por género a 64 números, sin término independiente: una película sin géneros aporta cero.'),
                ('self.texto =', 'Solo si el modelo usa texto; si no, la torre no tiene esa capa.')]),
       ('def torre_usuario', [('suma = self.historia', 'Los 50 vectores de la historia, sumados.'),
                              ('n = (hist > 0)', 'Cuántos no son relleno; con <code>clamp</code>, al menos 1 para no dividir por cero.'),
                              ('F.normalize(self.usuario', 'El promedio, por dos capas, y a largo 1.'),
                              ('x = self.item_id(ids)', 'El id y los géneros sumados.'),
                              ('x = x + self.texto', 'Más el texto, si hay.')]),
       ('def perdida', [('logits = u @ v.T', 'La matriz de productos del lote, dividida por la temperatura: la figura ML04.6.'),
                        ('log_q[objetivos]', 'A cada columna le resta el logaritmo de la frecuencia de su película: la figura ML04.7.'),
                        ('choque =', 'Verdadero donde dos filas tienen la misma película, salvo en la diagonal.'),
                        ('masked_fill', 'Esas celdas valen menos infinito: el softmax les da 0.'),
                        ('cross_entropy', 'La respuesta correcta de la fila i es la columna i.')]),
       ('def log_frecuencia', [('np.bincount', 'Cuántas veces es cada película el positivo de un ejemplo.'),
                               ('np.maximum', 'Al menos 1, para que el logaritmo no sea menos infinito; después, dividido por el total.'),
                               ('def nombre', 'El nombre dice cómo se entrenó: <code>torres</code>, <code>torres-sin-logq</code>, <code>torres-texto</code>.'),
                               ('def ruta', 'Los tres archivos de un modelo van juntos.')]),
       ('def entrenar', [('torch.manual_seed', 'Dos semillas: la de los pesos iniciales y la del orden de los lotes. La misma corrida en la misma máquina da los mismos números.'),
                         ('Torres(n_items', 'El modelo, con o sin capa de texto según lleguen vectores.'),
                         ('torch.optim.Adam', 'Adam con la tasa de <code>config.TORRES</code>.'),
                         ('log_q = log_frecuencia', 'Con <code>--sin-logq</code>, no hay corrección.')]),
       ('curva, t0', [('torch.randperm', 'Un orden nuevo en cada época: los lotes cambian de compañeros, y los negativos también.'),
                      ('o = obj[b]', 'Las películas positivas del lote.'),
                      ('G[o]', 'Los géneros de cada una, buscados en la tabla por número.'),
                      ('opt.zero_grad', 'Borrar los gradientes del lote anterior, calcular los nuevos y dar el paso.'),
                      ('curva.append', 'La pérdida media de la época, que tiene que bajar.')]),
       ('@torch.no_grad()', [('@torch.no_grad()', 'Sin recordar el cálculo: no hay <code>backward</code>.'),
                             ('modelo.eval()', 'Modo de servir.'),
                             ('historias_actuales', 'Un vector por persona, con su historia al final del entrenamiento.'),
                             ('V = modelo.torre_item', 'Un vector por cada película del catálogo, también las que no tienen número: esas usan el 0 y sus géneros.'),
                             ('"en_train"', 'Cuáles tienen número: el índice normal solo usa esas.')]),
       ('def guardar', [('ejemplos.pares', 'Los pares del paso 2.'),
                        ('txt = txt_de(sorted', 'El texto en el orden de los números, con la fila 0 en ceros.'),
                        ('entrenar(hist, obj', 'El entrenamiento.'),
                        ('torch.save', 'Los pesos y los datos que hacen falta para rearmar el modelo.'),
                        ('np.savez', 'Los vectores: lo único que necesitan los índices.')]),
       ('def cargar_modelo', [('weights_only=True', 'Solo tensores y tipos simples: un <code>.pt</code> manipulado no puede ejecutar código al cargarse.'),
                              ('load_state_dict', 'Los pesos en un modelo con la misma forma.'),
                              ('raise SystemExit', 'Sin vectores, un mensaje que dice qué correr.')])]))
add(pydef('<code>u @ v.T</code> multiplica matrices: 512 × 64 por 64 × 512 da 512 × 512. <code>x[None, :]</code> agrega una dimensión adelante, para que una fila se reste a todas las filas a la vez (<em>broadcasting</em>). <code>tensor.item()</code> saca el número de un tensor de un solo valor. Las anotaciones de tipo, como <code>-&gt; torch.Tensor</code>, están en <a href="ia00-laboratorio.html#py-tipos">IA00</a>.'))
add(predict('ml04-p-perdida'))
add(try_('uv run reco entrenar', 'Primero <code>… ejemplos, … películas conocidas, … géneros</code>, con los mismos números del paso 2. Después diez líneas <code>época  1: pérdida …</code>, una por época, con la pérdida bajando. Al final, <code>torres: … s; guardado en datos/modelos/por-usuario/torres.pt y datos/modelos/por-usuario/torres.npz</code>. Anota los segundos y la pérdida de la última época.'))
add(callout('def', 'Lee la curva', '<p>Un valor de referencia: un modelo que reparte lo mismo entre las 512 columnas de un lote pierde ln 512 = 6.24 por fila. Con la corrección por frecuencia los números se corren, así que no compares la pérdida de <code>torres</code> con la de <code>torres-sin-logq</code>: compara cada curva consigo misma. Lo que importa es que baje de época en época. Si una época sube mucho, la tasa es alta para estos datos. Si no baja nunca, revisa que la historia no sea toda ceros: el paso 2 tiene la prueba.</p>'))
add(try_('uv run reco entrenar --sin-logq', 'Las mismas líneas, con <code>torres-sin-logq</code> al final. La falla 1 compara los dos modelos.'))
add(errs([('falta datos/modelos/por-usuario/torres.npz: corre antes uv run reco entrenar --modo por-usuario', 'lo dice cualquier comando que use los vectores antes de entrenar.'),
          ('RuntimeError: mat1 and mat2 shapes cannot be multiplied', 'la tabla de géneros y el modelo no tienen las mismas columnas: borra <code>datos/modelos/</code> y entrena de nuevo con los datos actuales.')]))
add(contra('El conteo de ML01 no se entrena: cuenta. Las torres tardan los segundos que anotaste, cada vez que cambian los datos. Esos segundos son el primer costo de la tabla del informe.'))
add(done(['Los datos descargados y partidos.', 'Un catálogo numerado y los pares de entrenamiento.', 'Dos modelos entrenados, con y sin corrección, y sus vectores en disco.'],
         'ls datos/modelos/por-usuario/', '<code>torres.json</code>, <code>torres.npz</code>, <code>torres.pt</code> y los mismos tres con <code>torres-sin-logq</code>.'))

# ---------- paso 4
add(step('paso-texto', 'Paso 4. El vector de texto',
         step_map('texto ollama dtexto torres', 'El título y los géneros de cada película.', 'Un vector de texto por película en <code>datos/texto/peliculas.npz</code>, y el modelo <code>torres-texto</code>.',
                  'La torre de ítem puede leer de qué trata una película, no solo sus géneros.', f'<a href="{IA5}#ae-embeddings">Los embeddings de IA05</a>', 'unos 30 min'), '',
         opt='No hace falta para terminar: necesita Ollama, y el informe y la API funcionan sin él. Hazlo si quieres saber si el título le suma algo a los géneros.'))
add(f'<p>Una película nueva tiene géneros, pero dos dramas pueden no parecerse en nada. Un modelo de embeddings de texto convierte una frase en un vector donde las frases parecidas quedan cerca, como en <a href="{IA5}#ae-embeddings">IA05</a>. Aquí la frase es el título con sus géneros, y el vector entra a la torre de ítem por una capa más. Se calcula una vez, antes de entrenar, porque no cambia.</p>\n')
add(W('python', 'reco/texto.py', 'Pide a Ollama un vector por película y lo guarda; después lo devuelve por id.', '<code>reco texto</code>, <code>torres.py</code> y la API.',
      'Los títulos y géneros de <code>peliculas.parquet</code>.', '<code>datos/texto/peliculas.npz</code>, y una función de ids a vectores.', 'texto ollama dtexto',
      ['Armar una frase por película con su título y sus géneros.', 'Mandar las frases a Ollama de a 64 y juntar los vectores.',
       'Guardar los vectores con el id de cada película.', 'Para leerlos, devolver una función que pone en ceros las películas que no tiene.'],
      [('"""', [('import urllib.request', 'La librería estándar alcanza para un <code>POST</code> con JSON: no hace falta otra dependencia.'),
                ('PREFIJO =', 'nomic-embed-text espera un prefijo que diga para qué es el texto; <code>search_document</code> es el de los documentos que se van a buscar.'),
                ('def frase', 'Por ejemplo: <code>search_document: Toy Story (1995). Géneros: Adventure, Animation, Children, Comedy, Fantasy.</code>')]),
       ('def embeber', [('cuerpo = json.dumps', 'El modelo y una lista de frases: <code>/api/embed</code> acepta varias en una request.'),
                        ('/api/embed', 'La ruta de embeddings de Ollama; responde con <code>embeddings</code>, una lista de vectores.'),
                        ('timeout=120', 'La primera request carga el modelo en memoria y tarda más.'),
                        ('for i in range(0, len(frases), lote)', 'De a 64 frases, con el avance en la misma línea.'),
                        ('np.savez(RUTA', 'Los ids y los vectores, en el orden de los ids.')]),
       ('def cargar', [('raise SystemExit', 'Sin el archivo, el mensaje dice qué correr y qué hace falta.'),
                       ('fila = {', 'Del id a su fila.'),
                       ('def de(', 'Una función que se lleva los vectores consigo.'),
                       ('if relleno else out', 'Con <code>relleno</code>, una fila de ceros adelante: el número 0 de la tabla de la torre.')])]))
add(predict('ml04-p-texto'))
add(try_('''ollama pull nomic-embed-text
uv run reco texto
uv run reco entrenar --texto''', '<code>texto</code> cuenta <code>64 de …</code> hasta el total y termina con <code>… vectores de … números en datos/texto/peliculas.npz</code>: el segundo número es la dimensión del modelo de texto, que el código lee de la respuesta. <code>entrenar --texto</code> imprime lo mismo que en el paso 3 y guarda <code>torres-texto</code>.'))
add(errs([('urllib.error.URLError: <urlopen error [Errno 111] Connection refused>', 'Ollama no está corriendo: ábrelo o corre <code>ollama serve</code>. En Windows, el error dice <code>[WinError 10061]</code>.'),
          ('urllib.error.HTTPError: HTTP Error 404: Not Found', 'falta el modelo: <code>ollama pull nomic-embed-text</code>.')]))

# ---------- hito 2
add(hito(2, 3, 150, 'Tres índices y una base', 'Los vectores de las películas en la búsqueda exacta, HNSW, IVF-PQ y pgvector, cada uno medido contra la exacta; y el informe contra la línea base.',
         [('paso-indices', 'Tres índices y la vara exacta'), ('paso-pgvector', 'El mismo índice en pgvector'), ('paso-informe', 'El informe con recall@100')]))

# ---------- paso 5
add(step('paso-indices', 'Paso 5. Tres índices y la vara exacta',
         step_map('indices recuperar informe dindices', 'Los vectores de <code>torres.npz</code>.', 'Tres archivos <code>.faiss</code> en <code>datos/indices/por-usuario/</code> y una tabla con su recall contra la exacta, su memoria y su latencia.',
                  'Las películas ya no se puntúan todas: se buscan.', '<a href="#ae-ann">Tres índices</a> y <a href="#ae-filtros">filtrar sin perder candidatos</a>', 'unos 50 min'), ''))
add('<p>Tres archivos: los índices, el recomendador que los usa y el informe, que además de medir el modelo mide los índices. <code>informe.py</code> va completo aquí porque <code>reco indexar</code> vive en él; sus otras dos partes se usan en los pasos 6 y 7.</p>\n')
add(W('python', 'reco/indices.py', 'Construye, mide, guarda y carga los tres índices de FAISS, y busca con o sin filtro.',
      '<code>recuperar.py</code>, <code>informe.py</code>, <code>fallas.py</code> y la API.', 'Los vectores de las películas y, para buscar, los de las personas.',
      'Las k posiciones más cercanas de cada consulta, con su puntaje.', 'indices dindices',
      ['Construir el índice pedido con los vectores en orden: la posición i del índice es la fila i de V.', 'Medir lo que ocupa serializado.',
       'Para buscar con filtro, armar los parámetros con un selector de posiciones permitidas.', 'Comparar con la exacta: qué fracción de sus vecinos encontró el índice.',
       'Medir la latencia de a una consulta, y guardar y cargar los índices.'],
      [('"""', [('TIPOS =', 'Los tres, en el orden del informe: la exacta va primero porque es la vara de los otros dos.'),
                ('np.ascontiguousarray', 'FAISS pide float32 y memoria contigua; numpy no siempre la da después de un recorte.')]),
       ('def construir', [('V, d, t0', 'La dimensión sale de los vectores: 64 con la configuración de la guía.'),
                          ('IndexFlatIP(d)', 'La exacta: guarda los vectores tal cual y compara con todos.'),
                          ('IndexHNSWFlat', 'HNSW con 32 vecinos por nodo y producto interno.'),
                          ('efSearch =', 'Las dos anchuras del recorrido: 200 al construir y 128 al buscar. La de búsqueda se puede cambiar después sin reconstruir.')]),
       ('elif tipo == "ivfpq"', [('IndexIVFPQ(', 'Un cuantizador grueso (las celdas), la dimensión, las celdas, los subvectores y los bits.'),
                                ('idx.train(V)', 'k-means para las celdas y para los centroides de cada subvector. Con unas 9 000 películas, FAISS puede avisar que tiene pocos puntos para 256 centroides por subvector; es un aviso, no un error.'),
                                ('idx.nprobe =', 'Cuántas celdas mira cada consulta.'),
                                ('idx.add(V)', 'Agregar los vectores, que también es lo que hace la API con una película nueva.'),
                                ('serialize_index', 'El índice como bytes: lo que ocupa en disco, cerca de lo que ocupa en memoria.')]),
       ('def parametros', [('IDSelectorBatch', 'Un conjunto de posiciones permitidas. El índice consulta este selector antes de aceptar un vecino.'),
                           ('SearchParametersHNSW', 'Cada tipo de índice tiene su clase de parámetros; se copia la anchura o las celdas para no cambiarlas al filtrar.'),
                           ('p.sel = sel', 'El selector va dentro de los parámetros de esta búsqueda, no del índice: dos requests pueden filtrar distinto a la vez.'),
                           ('p, _sel = parametros', 'Se guarda el selector en una variable aunque no se use: si Python lo liberara antes de la búsqueda, FAISS leería memoria ya liberada.')]),
       ('def recall_contra_exacta', [('set(a[a >= 0])', 'Sin los −1, que son huecos; dividido por k, no por los que devolvió.'),
                                     ('for q in Q', 'De a una consulta, como llegan a la API, y no todas juntas: en lote, FAISS reparte entre hilos y la latencia por consulta parecería menor.'),
                                     ('np.percentile', 'La mediana y el percentil 99 en milisegundos.')]),
       ('def ruta', [('def ruta', 'Un archivo por modo, modelo e índice; el sufijo lo usa quien quiera guardar variantes.'),
                     ('faiss.write_index', 'El formato propio de FAISS.'),
                     ('raise SystemExit', 'Sin índice, el mensaje dice qué correr.')])]))
add(pydef('<code>idx.search(Q, k)</code> devuelve dos arreglos de forma (consultas, k): los puntajes y las posiciones, en ese orden. Cuando no encuentra k vecinos, rellena con −1. Por eso <code>buscar</code> los devuelve al revés, posiciones primero, y todo el código filtra <code>p &gt;= 0</code>.'))
add(W('python', 'reco/recuperar.py', 'Arma un recomendador con un índice: busca, saca lo visto y rellena con lo popular.',
      '<code>reco candidatos</code>, <code>informe.py</code> y <code>fallas.py</code>.', 'Los vectores de un modelo, un índice y un relleno.',
      'Una función con la firma del evaluador de ML00, y una lista impresa.', 'recuperar indices',
      ['Elegir qué películas entran al índice: las del entrenamiento o todas.', 'Para una persona con vector, buscar k más tantas como vio, sacar lo visto y cortar en k.',
       'Si faltan, completar con el conteo; si la persona no tiene vector, solo el conteo.', 'Para la terminal, imprimir la lista con títulos.'],
      [('"""', [('dentro = vec', 'Por defecto, solo las películas del entrenamiento: las demás tienen vector, pero el índice normal se construye con lo que había. La falla 2 cambia esto.'),
                ('self.fila =', 'Del id de la persona a su fila de U.'),
                ('def permitidas', 'Las posiciones con stock, en el orden del índice.')]),
       ('def recomendador', [('if usuario not in esp.fila', 'Sin vector, el conteo.'),
                             ('k + len(vistos)', 'Pide de más: en el peor caso, todo lo que vio está entre los primeros.'),
                             ('not in vistos][:k]', 'Sin los −1 y sin lo visto, los k primeros.'),
                             ('if len(lista) < k', 'Una lista corta se completa con el conteo, sin repetir.')]),
       ('def mostrar', [('raise SystemExit', 'Un usuario sin vector termina con un mensaje.'),
                        ('permitidas = esp.permitidas()', 'Con <code>--solo-stock</code>, el filtro va durante la búsqueda.'),
                        ('for i, m in enumerate', 'Posición, id y título.')])]))
add(W('python', 'reco/informe.py', 'Mide los índices contra la exacta, mide pgvector y mide los candidatos contra la línea base.',
      '<code>reco indexar</code>, <code>reco pgvector</code> y <code>reco informe</code>.', 'Los vectores, los índices guardados y la partición.',
      'Tres tablas impresas, y un CSV en <code>datos/informe/</code>.', 'informe dinforme dindices',
      ['Indexar: construir cada índice, guardarlo y medir su recall contra la exacta, su memoria y su latencia con las consultas de todas las personas.',
       'pgvector: cargar los vectores, y medir lo que devuelve, su recall y su latencia con tres valores de <code>ef_search</code>.',
       'Informe: medir el azar, el conteo, cada modelo con la exacta y el modelo elegido con HNSW e IVF-PQ, con recall@100, su intervalo y la diferencia contra el conteo.'],
      [('"""', [('for tipo in indices.TIPOS', 'Las consultas son los vectores de las 610 personas: la carga real, no vectores al azar.'),
                ('exacta = pos if tipo', 'La primera vuelta es la exacta, y queda como vara de las otras dos.')]),
       ('def medir_pg', [('Q = esp.U[:consultas]', '200 consultas alcanzan: cada una cruza un socket.'),
                         ('exacta, _ = indices.buscar', 'La vara, calculada con FAISS sobre los mismos vectores.'),
                         ('pg.cargar(conn', 'Rehace la tabla y el índice cada vez: el comando se puede repetir.'),
                         ('posicion =', 'pgvector devuelve <code>movie_id</code>; para comparar con FAISS, se pasa a posiciones.')]),
       ('filas = []', [('for ef in (40', 'El valor por defecto de pgvector, el de la guía y uno alto.'),
                       ('pos[i, :len(ids)]', 'Si la base devolvió menos de 100, el resto queda en −1 y cuenta como no encontrado.'),
                       ('"devueltos"', 'Cuántas filas devolvió en promedio: con <code>ef_search</code> en 40, como mucho 40.'),
                       ('pg.plan', 'El plan de la primera consulta, para ver que usa el índice.')]),
       ('def variantes', [('"azar": azar', 'El piso y la línea base, como siempre.'),
                          ('for otro in', 'Cada modelo que exista, con la búsqueda exacta: así se compara el modelo sin mezclar el error del índice.'),
                          ('for tipo in ("hnsw"', 'El modelo elegido con los dos índices: la diferencia con su fila exacta es lo que cuesta el índice.')]),
       ('def resumir', [('bootstrap.intervalo', 'La media y su intervalo del 95&#8239;%.'),
                        ('bootstrap.diferencia', 'La diferencia pareada contra el conteo, usuario por usuario.'),
                        ('f"{dif:+.4f}', 'Con signo, para leer de un vistazo quién gana.')]),
       ('def informe', [('evaluar.por_usuario', 'Cada variante, medida con el evaluador de ML00 y k = 100.'),
                        ('resumir(out', 'La tabla.'),
                        ('f"{modo}-{nom}-k{k}.csv"', 'Un CSV por modo, modelo y k.')])]))
add(predict('ml04-p-filtro'))
add(try_('''uv run reco indexar
uv run reco candidatos 1
uv run reco candidatos 1 --solo-stock''', '<code>indexar</code> imprime <code>== torres, … consultas, k = 100</code> (una consulta por persona con vector) y una tabla de tres filas con <code>indice</code>, <code>vectores</code>, <code>construccion_s</code>, <code>MB</code>, <code>recall_vs_exacta</code>, <code>p50_ms</code> y <code>p99_ms</code>. La fila <code>exacta</code> tiene recall 1.0 por definición. <code>candidatos 1</code> imprime <code>usuario 1: … vistas, índice hnsw, sin filtro</code> y veinte líneas; con <code>--solo-stock</code>, la cabecera dice <code>solo con stock</code> y la lista cambia donde había películas sin stock.'))
add(callout('def', 'Lee la tabla', '<p>Tres preguntas. ¿Cuánto recall pierde cada índice? Si HNSW queda cerca de 1, el grafo encuentra casi todo. ¿Cuánto ocupa? IVF-PQ tiene que ocupar mucho menos que la exacta: 16 bytes por vector contra 256, más sus centroides. ¿Cuánto tarda? Con unas 9 000 películas, la exacta también es rápida: la ventaja de un índice aparece con catálogos mucho más grandes, y la cuenta está en <a href="#limitaciones-costo">Limitaciones</a>.</p>'))
add(errs([('falta datos/indices/por-usuario/torres-hnsw.faiss: corre antes uv run reco indexar --modo por-usuario', '<code>candidatos</code> lee el índice guardado.'),
          ('WARNING clustering … points to 256 centroids: please provide at least 9984 training points', 'el aviso de IVF-PQ con un catálogo chico. Lo puedes ignorar; con 4 bits por subvector desaparece, a cambio de comprimir más.')]))

# ---------- paso 6
add(step('paso-pgvector', 'Paso 6. El mismo índice en pgvector',
         step_map('pg postgres', 'Los vectores de <code>torres.npz</code> y el contenedor de PostgreSQL.', 'Una tabla <code>vectores</code> con su índice HNSW, y una tabla con lo que devuelve con tres valores de <code>ef_search</code>.',
                  'El índice vive en una base: se filtra con SQL y se respalda como cualquier tabla.', '<a href="#ae-pgvector">El mismo índice dentro de PostgreSQL</a>', 'unos 40 min'), ''))
add(W('python', 'reco/pg.py', 'Conecta con PostgreSQL, carga los vectores con su índice y busca con o sin filtro de stock.',
      '<code>informe.medir_pg</code> y <code>fallas.py</code>.', 'Los ids, los vectores y el stock de cada película.', 'Una tabla con índice, y listas de <code>movie_id</code>.', 'pg postgres',
      ['Conectar en modo autocommit y registrar el tipo <code>vector</code>.', 'Rehacer la tabla, cargar las filas y construir el índice después de cargar.',
       'Ajustar <code>ef_search</code> y el escaneo iterativo de la sesión.', 'Buscar ordenando por producto interno, con o sin <code>WHERE en_stock</code>; ver el plan; medir la latencia.'],
      [('"""', [('autocommit=True', 'Cada sentencia se confirma sola, salvo dentro de un bloque de transacción.'),
                ('raise SystemExit', 'Sin base, un mensaje que dice qué correr.'),
                ('register_vector(conn)', 'Desde aquí, un arreglo de numpy viaja como <code>vector</code> y vuelve como arreglo.')]),
       ('def cargar', [('DROP TABLE', 'Todo en una transacción: si algo falla a mitad, la tabla anterior queda como estaba.'),
                       ('vector({int(d)})', 'La dimensión sale de los vectores. <code>int</code> asegura que lo que entra al SQL es un número.'),
                       ('executemany', 'Una sentencia con muchas filas: psycopg 3 las manda en una tanda.'),
                       ('vector_ip_ops', 'El índice HNSW para producto interno, con las mismas perillas que FAISS. Construirlo después de cargar es más rápido que mantenerlo mientras se inserta.'),
                       ('ANALYZE', 'Estadísticas nuevas para el planificador.')]),
       ('def ajustar', [('hnsw.ef_search', 'Cuántos candidatos junta el recorrido; también es el máximo de filas que devuelve.'),
                        ('iterative_scan', 'Con <code>relaxed_order</code>, si el filtro deja pocas filas, sigue recorriendo el grafo. El orden puede salir un poco desordenado; con <code>strict_order</code> no, a cambio de más trabajo.'),
                        ('WHERE en_stock', 'El filtro es SQL común; la consulta es la misma con o sin él.'),
                        ('ORDER BY v <#>', 'El producto interno negativo, de menor a mayor: primero el más parecido. El <code>%s</code> lo completa psycopg, sin pegar texto.'),
                        ('def plan', '<code>EXPLAIN</code> de la misma consulta.')]),
       ('def latencias', [('buscar(conn, q, k, solo_stock)', 'Incluye el viaje a la base y vuelta: es lo que pagaría la API.')])]))
add(predict('ml04-p-pgvector'))
add(try_('''docker compose up -d
docker compose ps
uv run reco pgvector''', '<code>docker compose ps</code> muestra el servicio <code>postgres</code> con <code>healthy</code> después de unos segundos. <code>pgvector</code> imprime <code>== pgvector: … filas e índice en … s, 200 consultas, k = 100</code>, una tabla con tres filas (<code>ef_search</code> 40, 128 y 400) y el plan de una consulta. Si el plan tiene una línea <code>Index Scan using vectores_hnsw on vectores</code>, la base usa el índice, y con <code>ef_search</code> en 40, <code>devueltos</code> es como mucho 40, como dice la documentación de pgvector. Si dice <code>Seq Scan</code> con un <code>Sort</code>, el planificador decidió que con pocas filas leer la tabla entera sale más barato: entonces <code>devueltos</code> es 100 con los tres valores y el recall es 1.'))
add(callout('def', 'Lee la tabla', '<p>Con el índice y <code>ef_search</code> en 40, el recall contra la exacta no puede pasar de 0.4: faltan 60 filas en cada lista, y la API recibiría listas cortas sin ningún error. Con 128 y 400, <code>devueltos</code> llega a 100 y el recall sube; compara la latencia con la de HNSW en FAISS del paso 5. La diferencia es el viaje a la base y el planificador, no el grafo.</p>'))
add(errs([('no hay PostgreSQL en postgresql://reco:reco@127.0.0.1:55440/reco: corre docker compose up -d', 'el contenedor no está arriba, o todavía no está <code>healthy</code>.'),
          ('psycopg.errors.UndefinedObject: type "vector" does not exist', 'el volumen se creó antes de montar <code>db/init.sql</code>. <code>docker compose down -v</code> borra el volumen, y <code>up -d</code> lo crea con la extensión.')]))

# ---------- paso 7
add(step('paso-informe', 'Paso 7. El informe con recall@100',
         step_map('informe dinforme', 'Los modelos entrenados y sus índices.', 'Una tabla y un CSV con el recall@100 de cada variante contra el conteo.',
                  'Sabes si las torres le ganan a lo popular y cuánto cuesta buscar con un índice.', f'<a href="{ML1}#ae-pareada">La diferencia pareada de ML01</a>', 'unos 30 min'), ''))
add('<p>El código ya está en <code>informe.py</code>. Este paso lo corre y lee la tabla. La métrica es recall@100 y no NDCG@10: los candidatos no se muestran, los ordena otra etapa, y lo que importa es que lo bueno esté entre ellos.</p>\n')
add(predict('ml04-p-informe'))
add(try_('''uv run reco azar
uv run reco informe''', '<code>informe</code> imprime <code>== modo por-usuario, k = 100: media [intervalo del 95 %], 1000 remuestreos</code> y una fila por variante: <code>azar</code>, <code>conteo</code>, <code>torres exacta</code>, <code>torres-sin-logq exacta</code> (y las de texto, si las entrenaste), <code>torres hnsw</code> y <code>torres ivfpq</code>. Al final, <code>guardado en datos/informe/por-usuario-torres-k100.csv</code>. La tabla para leerla está en <a href="#comprueba-informe">Cómo comprobar</a>.'))
add(contra('Si la fila <code>torres exacta</code> no le gana al conteo con el intervalo entero arriba de cero, el modelo no aporta como generador de candidatos, por bien que funcionen los índices. Si le gana y <code>torres hnsw</code> queda casi igual, el índice no cuesta nada que se note. Son dos preguntas distintas, y el informe responde las dos.'))
add(done(['Tres índices de FAISS guardados y medidos contra la exacta.', 'Los mismos vectores en pgvector, con su HNSW medido.', 'Un informe con recall@100 de cada variante contra el conteo.'],
         'ls datos/indices/por-usuario/ datos/informe/', 'Tres archivos <code>torres-…faiss</code> (exacta, hnsw e ivfpq) y <code>por-usuario-torres-k100.csv</code>.'))

# ---------- hito 3
add(hito(3, 3, 60, 'Candidatos por HTTP', 'Una API que devuelve los candidatos de una persona, con o sin el filtro de stock, y recibe películas nuevas sin reconstruir el índice.',
         [('paso-api', 'La API de candidatos')]))

# ---------- paso 8
add(step('paso-api', 'Paso 8. La API de candidatos',
         step_map('api curl memoria dmodelos dindices', 'El modelo, sus vectores y el índice HNSW.', 'Una API en <code>127.0.0.1:8000</code> con tres rutas.',
                  'Los candidatos se piden por HTTP, y una película nueva entra al índice en el momento.', '<a href="#ae-frescura">Un índice que cambia</a>', 'unos 45 min'), ''))
add(W('python', 'reco/api.py', 'Sirve los candidatos de una persona y agrega películas nuevas al índice en memoria.', 'curl, un navegador o cualquier cliente HTTP.',
      'Requests HTTP con un id de persona o una película nueva.', 'JSON con los candidatos, o con la posición de la película nueva.', 'api memoria',
      ['Cargar una vez el modelo, los vectores, el índice, lo que vio cada persona, los títulos y lo popular.',
       'Preparar una función que convierte título y géneros en un vector con la torre de ítem y el id 0.',
       'Candidatos: si la persona tiene vector, buscar con el candado tomado, sacar lo visto y cortar en k; si no, lo popular.',
       'Película nueva: validar los géneros, calcular el vector y agregarlo al índice con el candado tomado, rechazando un id repetido.'],
      [('"""', [('import threading', 'Para el candado.'),
                ('from functools import lru_cache', 'Para cargar todo una sola vez.'),
                ('app = FastAPI', 'La app.')]),
       ('class Servicio', [('self.movies = list', 'Una lista de Python, no un arreglo: crece con cada película nueva.'),
                           ('self.stock =', 'El stock de cada posición, también como lista.'),
                           ('threading.Lock()', 'FastAPI corre las funciones sin <code>async</code> en varios hilos. Un <code>add</code> mientras otro hilo busca puede dejar el índice a medias: el candado los pone en fila.'),
                           ('def popular', 'Sin vector, lo popular, con <code>null</code> donde no hay puntaje ni stock.')]),
       ('@lru_cache', [('@lru_cache', 'La primera request carga y las siguientes reusan. Las pruebas reemplazan esta función por un servicio de juguete.'),
                       ('status_code=503', 'Sin modelo, la API responde que no está lista en lugar de caerse.'),
                       ('idx = indices.cargar', 'El índice de <code>RECO_INDICE</code>, HNSW por defecto.'),
                       ('vistos = {', 'Lo que vio cada persona en el entrenamiento.'),
                       ('populares =', 'El conteo, ya ordenado.')]),
       ('columna = {', [('columna = {', 'Los géneros con los que se entrenó el modelo, guardados en su <code>.pt</code>: la API no depende del catálogo actual.'),
                        ('torch.zeros((1', 'La fila de géneros de la película nueva, como en el entrenamiento.'),
                        ('if meta["texto"]', 'Si el modelo usa texto, Ollama tiene que estar corriendo para agregar películas.'),
                        ('torch.zeros(1, dtype=torch.long)', 'El id 0: el modelo no conoce esta película y la ve solo por lo que trae.'),
                        ('Srv = Annotated', 'Cada ruta recibe el servicio por dependencia.'),
                        ('Query(ge=1', 'k entre 1 y 500: FastAPI rechaza el resto con 422.')]),
       ('@app.get("/v1/usuarios', [('if user_id not in s.esp.fila', 'Sin vector, lo popular, y <code>fuente</code> lo dice.'),
                                   ('with s.candado', 'La búsqueda con el candado tomado: ningún <code>add</code> puede entrar a la vez.'),
                                   ('k + len(vistos)', 'Pide de más, como el recomendador del paso 5, con el filtro durante si lo piden.'),
                                   ('s.movies[p] not in vistos][:k]', 'Sin −1 y sin lo visto.'),
                                   ('"devueltos"', 'Cuántos salieron: con un filtro muy selectivo, puede ser menos que k.')]),
       ('class Nueva', [('Field(gt=0)', 'Pydantic valida el cuerpo: id positivo, título de 1 a 200 caracteres y de 1 a 10 géneros.'),
                        ('desconocidos = sorted', 'Un género que el modelo no vio no tiene columna: 422 con la lista.'),
                        ('with s.candado', 'El chequeo del id y el <code>add</code> bajo el mismo candado: dos requests con el mismo id no pueden entrar las dos.'),
                        ('s.idx.add(v)', 'La película entra al final del índice. HNSW la conecta con sus vecinos; no hace falta reconstruir nada.')])]))
add(pydef('<code>Annotated[Servicio, Depends(servicio)]</code> le dice a FastAPI que ese parámetro no viene de la request: lo calcula la función <code>servicio</code>. Pydantic y las dependencias están en <a href="ia00-laboratorio.html#py-pydantic">IA00</a>.'))
add(predict('ml04-p-api'))
add(try_('''uv run reco servir
# en otra terminal:
curl -s http://127.0.0.1:8000/salud
curl -s "http://127.0.0.1:8000/v1/usuarios/1/candidatos?k=5"
curl -s "http://127.0.0.1:8000/v1/usuarios/1/candidatos?k=5&solo_stock=true"
curl -s "http://127.0.0.1:8000/v1/usuarios/99999/candidatos?k=5"''', '<code>salud</code> responde <code>{"api":"ok","version":"torres-hnsw","vectores":…}</code>. El usuario 1 recibe <code>"fuente":"indice"</code> y cinco películas con su puntaje; con <code>solo_stock=true</code>, todas tienen <code>"en_stock":true</code>. El 99999 no existe: recibe <code>"fuente":"popular"</code> con <code>puntaje</code> en <code>null</code>.'))
add(try_('''curl -s -X POST http://127.0.0.1:8000/v1/peliculas \\
  -H "Content-Type: application/json" \\
  -d '{"movieId": 900001, "titulo": "Película de prueba", "generos": ["Animation", "Children"]}'
curl -s http://127.0.0.1:8000/salud
curl -s "http://127.0.0.1:8000/v1/usuarios/1/candidatos?k=500" | grep -o 900001''', 'El <code>POST</code> responde <code>201</code> con <code>posicion</code> y <code>vectores</code>, y <code>salud</code> muestra un vector más. El <code>grep</code> imprime <code>900001</code> si la película quedó entre los 500 candidatos del usuario 1, y nada si no: el índice ahora la puede devolver, pero no la obliga. Prueba con el usuario de algún niño de tu partición, o con géneros que le gusten al 1.'))
add(errs([('{"detail":"géneros que el modelo no conoce: [\'Animación\']"}', 'los géneros van como en MovieLens, en inglés: <code>Animation</code>, <code>Children</code>, <code>Sci-Fi</code>.'),
          ('{"detail":"la película 900001 ya está en el índice"}', 'el <code>POST</code> ya entró. El índice vive en memoria: reiniciar la API lo deja como estaba en disco.')]))
add(done(['Un modelo de dos torres y sus vectores.', 'Tres índices de FAISS y uno en pgvector, medidos contra la exacta.', 'Un informe contra la línea base.', 'Una API que sirve candidatos y recibe películas nuevas.'],
         'curl -s "http://127.0.0.1:8000/v1/usuarios/1/candidatos?k=3"', 'Un JSON con <code>"fuente":"indice"</code>, <code>"devueltos":3</code> y tres películas.'))
