# ML06, parte 2: endpoints, dependencias, infraestructura y el paso a paso en tres hitos.

# ---------------------------------------------------------------- endpoints
add('<h2 id="endpoints">Los endpoints</h2>\n')
add('<p>Hay ocho comandos y una API. Los comandos que miden reciben <code>--red</code> (<code>facebook</code> por defecto, o <code>sintetico</code>).</p>\n')
add(table(['Comando', 'Qué hace'], [
    ['<code>uv run pymk descargar</code>', 'Baja ego-Facebook de SNAP y comprueba su SHA-256.'],
    ['<code>uv run pymk preparar</code>', 'Genera el grafo sintético y esconde el 10&#8239;% de las aristas de los dos.'],
    ['<code>uv run pymk cargar</code>', 'Vacía Neo4j y carga los dos grafos.'],
    ['<code>uv run pymk listas</code>', 'Borra las listas de Redis y las carga con las aristas visibles.'],
    ['<code>uv run pymk sugerir 0</code>', 'Sugerencias con filtros para la persona 0. Opciones: <code>--k</code> y <code>--metodo</code>.'],
    ['<code>uv run pymk evaluar</code>', 'Recall@10 de seis métodos sobre las aristas escondidas, con intervalos.'],
    ['<code>uv run pymk comparar</code>', 'Neo4j contra Redis: p50, p99 y cuántas listas coinciden. Con <code>--sin-tope</code>, sin tope.'],
    ['<code>uv run pymk servir</code>', 'La API en <code>127.0.0.1:8000</code>.'],
    ['<code>uv run python fallas.py hub</code>, <code>fuga</code>, <code>bloqueo</code> o <code>viejo</code>', 'Provoca una de las cuatro fallas.'],
    ['<code>uv run pytest</code>', 'Las 22 pruebas, sin bases y sin datos.'],
]))
add(f'<p>Y la API {REF}. Sugerir es un <code>GET</code>; bloquear y rechazar son <code>POST</code> porque cambian algo (<a href="../modules/m02-apis.html#metodos">M02</a>). Un <code>GET</code> aquí sí deja huella: descuenta del cupo del día, y por eso repetirlo no cuesta dos veces.</p>\n')
add('''<div class="endpoint">
  <div class="ep-head"><span class="ep-method" data-m="GET">GET</span><code class="ep-path">/v1/usuarios/{persona}/sugerencias</code></div>
  <p class="ep-desc">Las sugerencias de una persona, ya filtradas, con los amigos en común que se pueden nombrar. Parámetros: <code>k</code> de 1 a 20 (10) y <code>metodo</code>: <code>comunes</code>, <code>jaccard</code>, <code>adamic_adar</code> (por defecto) o <code>ppr</code>.</p>
  <div class="ep-body">
    <p class="ep-sec">Request</p>
<pre data-lang="http"><code>GET /v1/usuarios/1/sugerencias HTTP/1.1
Host: 127.0.0.1:8000</code></pre>
    <p class="ep-sec">Respuesta 200, con los datos de juguete de <code>tests/test_api.py</code></p>
<pre data-lang="json"><code>{
  "persona": 1, "metodo": "adamic_adar", "devueltos": 2,
  "items": [ {"id": 2, "en_comun": [3, 4]}, {"id": 5, "en_comun": []} ]
}</code></pre>
    <p class="ep-sec">Códigos de respuesta</p>
    <ul class="ep-responses">
      <li><span class="st st--2xx">200</span><span>Las sugerencias. <code>devueltos</code> puede ser menor que <code>k</code> por los filtros o por el cupo.</span></li>
      <li><span class="st st--4xx">422</span><span><code>k</code> fuera de 1 a 20, un método desconocido o una persona que no es un número.</span></li>
    </ul>
  </div>
</div>
<div class="endpoint">
  <div class="ep-head"><span class="ep-method" data-m="POST">POST</span><code class="ep-path">/v1/usuarios/{persona}/bloqueos</code></div>
  <p class="ep-desc">Bloquea a otra persona. Desde ese momento ninguna de las dos ve a la otra. <code>/rechazos</code> tiene la misma forma, para "no me interesa".</p>
  <div class="ep-body">
    <p class="ep-sec">Request</p>
<pre data-lang="http"><code>POST /v1/usuarios/2/bloqueos HTTP/1.1
Content-Type: application/json

{"otro": 1}</code></pre>
    <p class="ep-sec">Respuesta 201</p>
<pre data-lang="json"><code>{"bloqueado": 1}</code></pre>
    <p class="ep-sec">Códigos de respuesta</p>
    <ul class="ep-responses">
      <li><span class="st st--2xx">201</span><span>Guardado en las dos direcciones.</span></li>
      <li><span class="st st--4xx">422</span><span><code>otro</code> negativo, o igual a la persona.</span></li>
    </ul>
  </div>
</div>
''')

# ---------------------------------------------------------------- dependencias
add('<h2 id="dependencias">Dependencias</h2>\n')
add(table(['Dependencia', 'Para qué'], [
    ['<code>neo4j</code> 6.4.1', 'El driver oficial: abre sesiones Bolt y manda Cypher con parámetros.'],
    ['<code>redis</code> 8.2.1', 'El cliente de Redis, con tuberías y transacciones.'],
    ['<code>fastapi</code> 0.170.0', 'La API: rutas, validación y dependencias.'],
    ['<code>uvicorn</code> 0.58.0', 'El servidor HTTP que corre la app.'],
    ['<code>pytest</code> 9.2.0 y <code>httpx</code> 0.29.0 (grupo <code>dev</code>)', 'Las pruebas; <code>httpx</code> lo usa el <code>TestClient</code>.'],
]))
add(f'<p>Versiones verificadas en PyPI el 28 de diciembre de 2026 {DOC}. No hay numpy ni pandas: los conjuntos de Python bastan para estas cuentas. El texto de la descarga, la generación y las métricas usa solo la biblioteca estándar.</p>\n')
add(W('toml', 'pyproject.toml', 'Declara el proyecto, sus dependencias exactas y el comando <code>pymk</code>.', '<code>uv sync</code> y <code>uv run</code>.',
      'Nada: lo escribes una vez.', 'Un entorno de Python 3.13 y el comando <code>pymk</code>.', 'terminal cli',
      ['Nombrar el proyecto y pedir Python 3.13.', 'Fijar las dependencias, y las de prueba en el grupo <code>dev</code>.', 'Crear el comando <code>pymk</code> y decir dónde están el paquete y las pruebas.'],
      [('[project]', [('"neo4j==', 'El driver de Neo4j, que habla Bolt.'), ('"redis==', 'El cliente de Redis.'), ('dev = ', 'Solo para probar; no van a producción.')]),
       ('[project.scripts]', [('pymk = ', 'El comando llama a <code>main</code> de <code>cli.py</code>.'), ('[build-system]', 'hatchling empaqueta la carpeta <code>personas/</code>.'), ('testpaths', 'pytest busca en <code>tests/</code>.')])]))

# ---------------------------------------------------------------- infraestructura
add('<h2 id="infraestructura">La infraestructura</h2>\n')
add('<p>Un proyecto de Python, una carpeta de datos y dos contenedores. Así queda:</p>\n')
add(code('bash', '''ml06-neo4j/
├── .python-version, .gitignore, pyproject.toml
├── compose.yaml          Neo4j con GDS, y Redis
├── fallas.py             las fallas: hub, fuga, bloqueo y viejo
├── personas/
│   ├── __init__.py
│   ├── config.py         rutas, constantes y perillas
│   ├── cli.py            los ocho comandos
│   ├── datos.py          descargar, generar y esconder
│   ├── cargar.py         cargar Neo4j
│   ├── grafo.py          Cypher y GDS
│   ├── medidas.py        las tres medidas, sin base
│   ├── listas.py         la misma consulta en Redis
│   ├── metricas.py, evaluar.py, comparar.py
│   ├── reglas.py         privacidad
│   ├── servicio.py       candidatos, filtros, cupo, explicación
│   └── api.py
└── tests/                22 pruebas'''))
add(whole('text', '.python-version', rd('.python-version'), 'Le dice a uv qué Python usar.', 'uv.', 'Nada.', 'Python 3.13.', 'terminal'))
add(whole('text', '.gitignore', rd('.gitignore'), 'Deja fuera del repositorio el entorno y los datos.', 'git.', 'Nada.', 'Un repositorio sin <code>datos/</code>.', 'terminal'))
add(figure(compare('fml06i', 'Qué contiene cada contenedor', 'Neo4j con el plugin GDS guarda el grafo en disco y proyecciones en memoria; Redis guarda conjuntos en memoria.',
                   ['imagen neo4j:2026.11.0-community', 'NEO4J_PLUGINS: graph-data-science', 'heap 1 GB y page cache 512 MB', 'puertos 57474 y 57687', 'healthcheck: gds.version()'],
                   ['imagen redis:8.12.2', 'sin contraseña', 'conjuntos en memoria, sin volumen', 'puerto 56379', 'healthcheck: redis-cli ping'], 'neo4j', 'redis', bad_left=False),
           '<b>Figura ML06.I.</b> Los dos servicios. El grafo de Neo4j sobrevive a reiniciar el contenedor; las listas de Redis se recargan con <code>pymk listas</code>.'))
add(W('yaml', 'compose.yaml', 'Levanta Neo4j con GDS y Redis, con puertos solo locales y un chequeo de salud cada uno.', '<code>docker compose up</code>.',
      'Las imágenes y, la primera vez, el plugin GDS de Internet.', 'Dos contenedores sanos.', 'neo4j redis',
      ['Nombrar el proyecto <code>ml06</code> para no chocar con otros.', 'Arrancar Neo4j con contraseña de laboratorio y el plugin GDS.', 'Fijar la memoria y publicar los puertos en <code>127.0.0.1</code>.', 'Comprobar que GDS cargó, no solo que Neo4j responde.', 'Arrancar Redis con su chequeo.'],
      [('name: ml06', [('image: neo4j', 'Imagen y versión fijas. La edición community es la libre.'),
                       ('NEO4J_PLUGINS', 'Al arrancar, la imagen descarga la versión de GDS que corresponde a ese Neo4j, aquí 2026.11.0.'),
                       ('heap_max', 'La memoria de la JVM: las proyecciones de GDS viven aquí.')]),
       ('    ports:', [('"127.0.0.1:57474', 'El navegador de Neo4j, para mirar el grafo.'), ('"127.0.0.1:57687', 'Bolt, por donde habla el driver.'),
                       ('neo4j-datos:/data', 'La base sobrevive a un reinicio.'), ('test: ["CMD", "cypher', 'El contenedor está sano solo si GDS responde.'), ('start_period', 'Margen para bajar el plugin la primera vez.')]),
       ('  redis:', [('image: redis', 'Redis 8.12.2.'), ('"127.0.0.1:56379', 'Otro puerto para no chocar con un Redis que ya tengas.'), ('volumes:', 'El volumen con nombre de Neo4j.')])]))
add(errs([('Error response from daemon: ports are not available', 'ya hay algo en 57474, 57687 o 56379. Cambia el número de la izquierda en el compose y la variable <code>PYMK_NEO4J</code> o <code>PYMK_REDIS</code>.'),
          ('unhealthy, con "Unknown function \'gds.version\'" en los logs', 'el plugin no se descargó (sin Internet al primer arranque). Corre <code>docker compose logs neo4j</code> y repite <code>docker compose up -d --force-recreate neo4j</code>.')]))

# ---------------------------------------------------------------- paso a paso
add('<h2 id="paso-a-paso">Paso a paso</h2>\n')
add('<p>Siete pasos en tres hitos. Copia cada archivo en su ruta; el recorrido explica las líneas marcadas.</p>\n')
add(hito(1, 3, 90, 'El grafo cargado', 'Tienes los dos grafos en Neo4j, con sus aristas escondidas aparte.', [('paso-datos', 'Proyecto y datos'), ('paso-carga', 'Cargar Neo4j')]))

# ---------- paso 1
add(step('paso-datos', 'Paso 1. El proyecto, los comandos y los datos',
         step_map('cli config datos snap carpeta', 'Nada: un directorio vacío.', 'Dos grafos en archivos de texto, con el 10&#8239;% apartado.', 'Ya hay un comando <code>pymk</code>.', '<a href="#ae-ocultar">Esconder aristas</a>', 'unos 30 min'), ''))
add('<p>Primero el paquete: sus constantes, sus comandos y el script que consigue los datos. El grafo de SNAP trae 4 039 personas y 88 234 amistades; el sintético es un anillo de 20 000 nodos con 20 vecinos, con el 10&#8239;% de aristas reconectadas (el modelo de mundo pequeño de Watts y Strogatz), y cinco cuentas "famosas" con 4 000 amigos cada una.</p>\n')
add(why('Guardar los grafos como texto, un par por línea.', 'Parquet o una base: aquí bastan 300 000 líneas y se leen con los ojos.', 'Dos corridas con otra semilla dan grafos distintos: la semilla está en <code>config.py</code>.'))
add(figure(flow('fml061s', 'Lo que escribe preparar', 'El archivo de SNAP se lee y se normaliza; se genera el grafo sintético; los dos se parten en visibles y ocultas, cuatro archivos.',
                [('snap.txt.gz', '88 234 pares'), ('mundo pequeño', '200 000 + 20 000'), ('ocultar', '10 %, semilla'), ('4 archivos .tsv', 'visibles y ocultas')], 'db'),
           '<b>Figura ML06.9.</b> El sintético: 20 000 × 20 / 2 = 200 000 aristas del anillo, más 5 × 4 000 = 20 000 de los famosos.'))
add(whole('python', 'personas/__init__.py', rd('personas/__init__.py'), 'Marca la carpeta como paquete.', 'Python.', 'Nada.', 'El paquete <code>personas</code>.', 'config'))
add(W('python', 'personas/config.py', 'Junta las rutas, las constantes y las perillas.', 'Todos los módulos.', 'Variables de entorno opcionales: <code>PYMK_DATOS</code>, <code>PYMK_NEO4J</code>, <code>PYMK_NEO4J_CLAVE</code> y <code>PYMK_REDIS</code>.', 'Constantes.', 'config',
      ['Decir dónde viven los datos.', 'Guardar la URL y el SHA-256 de SNAP.', 'Fijar semilla, fracción oculta y el grafo sintético.', 'Fijar conexiones y perillas de los métodos.'],
      [('"""', [('DATOS = Path', 'La raíz de los datos; las pruebas no la usan.'), ('SHA256_SNAP', 'SNAP no publica checksum: este se calculó sobre su descarga el 28 de diciembre de 2026. Detecta archivos cortados o cambiados, no garantiza que el original sea correcto.')]),
       ('SEMILLA =', [('SEMILLA', 'La misma semilla en todo: generar, esconder y elegir personas.'), ('SINTETICO =', 'El tamaño del grafo sintético y de sus cuentas famosas.'), ('BASE_SINTETICA', 'Sus ids empiezan en 100 000 para no chocar con los de Facebook.'), ('NEO4J_URI', 'Bolt en el puerto del compose.'), ('REDIS_URL', 'La base 0 del Redis del compose.')]),
       ('ETIQUETAS =', [('ETIQUETAS', 'La etiqueta de Neo4j de cada red.'), ('TOPE =', 'El tope del segundo salto.'), ('CUPO_DIARIO', 'Sugerencias distintas por persona y por día.'), ('AMORTIGUACION', 'El <code>dampingFactor</code> de PageRank; la vuelta a casa es 1 − 0.85.')])]))
add(W('python', 'personas/cli.py', 'Define los ocho comandos y le pasa a cada uno sus opciones.', 'Tu terminal, con <code>uv run pymk …</code>.', 'Argumentos de la línea de comandos.', 'Lo que imprima cada comando.', 'cli terminal',
      ['Una función corta por comando que importa su módulo y lo llama.', 'Armar el analizador con un subcomando por función.'],
      [('"""', [('def _descargar', 'Cada comando importa su módulo adentro: <code>pymk --help</code> arranca sin conectar nada.'), ('def _listas', 'Carga Redis.')]),
       ('def _sugerir', [('def _sugerir', 'Imprime cada sugerencia con hasta cinco amigos en común.'), ('def _comparar', '<code>--sin-tope</code> pone un tope tan grande que no corta nada.'), ('uvicorn.run', 'La API escucha solo en tu máquina.')]),
       ('def main', [('for nombre, f, ayuda in [("descargar"', 'Cuatro comandos sin opciones.'), ('s = sub.add_parser("sugerir"', 'La persona es posicional: <code>pymk sugerir 0</code>.')]),
       ('for nombre, f, ayuda in [("evaluar"', [('for nombre, f, ayuda in [("evaluar"', 'Los dos comandos de medición comparten <code>--red</code>.'), ('s.add_argument("--sin-tope"', 'Se agrega al último del bucle, <code>comparar</code>.'), ('s = sub.add_parser("servir"', 'El puerto es 8000 salvo que digas otra cosa.')])]))
add(W('python', 'personas/datos.py', 'Descarga SNAP, genera el grafo sintético y aparta las aristas de examen.', '<code>pymk descargar</code> y <code>preparar</code>; después, todos leen con <code>datos.leer</code>.', 'La URL de <code>config.py</code> y la semilla.', 'Cuatro archivos <code>.tsv</code> en <code>datos/grafo/</code>.', 'datos snap carpeta',
      ['Bajar el archivo y comprobar su SHA-256.', 'Normalizar cada amistad como un par ordenado.', 'Construir el anillo y reconectar.', 'Esconder sin dejar a nadie aislado.', 'Escribir y leer los archivos.'],
      [('"""', [('def descargar', 'Descarga una sola vez y comprueba siempre.'), ('raise SystemExit', 'Si el archivo se cortó o cambió, se detiene.'), ('def par', 'La amistad es mutua: (3, 7) y (7, 3) son la misma.')]),
       ('def leer_snap', [('def leer_snap', 'El archivo trae un par por línea, separado por un espacio.'), ('a != b', 'Se descartan los bucles de un nodo consigo mismo.')]),
       ('def mundo_pequeno', [('def mundo_pequeno', 'Cada nodo se une a sus k/2 siguientes en el anillo.'), ('if azar.random() < beta', 'Con probabilidad beta, un extremo salta a un nodo al azar; si ya existe, se deja.'), ('def con_famosos', 'Cada famoso recibe seguidores distintos.')]),
       ('def ocultar', [('def ocultar', 'La función del examen.'), ('mezcla = sorted', 'Se ordena antes de mezclar para que la semilla dé siempre lo mismo.'), ('if grado[a] > 1', 'Nadie pierde su última arista.')]),
       ('def escribir', [('def escribir', 'Un par por línea, separado por un tabulador.'), ('def leer', 'Devuelve los pares, o dice qué comando falta.')]),
       ('def preparar', [('s = config.SINTETICO', 'El sintético se arma con los parámetros de <code>config.py</code>.'), ('desplazado = ', 'Sus ids se corren a partir de 100 000.'), ('for red, aristas', 'Los dos grafos pasan por el mismo corte.')])]))
add(predict('ml06-p-datos'))
add(try_('uv sync\nuv run pymk descargar\nuv run pymk preparar', 'La descarga imprime <code>ego-Facebook en datos/snap/facebook_combined.txt.gz</code>. <code>preparar</code> imprime una línea por red. Por la cuenta, deberían ser 79 411 visibles y 8 823 ocultas en <code>facebook</code>, y 198 000 y 22 000 en <code>sintetico</code>.'))
add(errs([('SHA-256 distinto: …', 'la descarga se cortó, o SNAP publicó otro archivo. Borra <code>datos/snap/</code> y repite; si vuelve a fallar, compara el tamaño antes de cambiar el hash.'),
          ('ModuleNotFoundError: No module named \'personas\'', 'falta <code>uv sync</code> o el archivo <code>personas/__init__.py</code>.')]))

# ---------- paso 2
add(step('paso-carga', 'Paso 2. Cargar Neo4j',
         step_map('cargar neo4j carpeta', 'Los cuatro archivos del paso 1.', 'Dos grafos en Neo4j, con las aristas ocultas de otro tipo.', 'Las amistades ahora se consultan.', '<a href="#ae-grafo">El grafo</a>', 'unos 30 min'), ''))
add('<p>Las aristas visibles se guardan como <code>AMIGO</code> y las escondidas como <code>OCULTA</code>. Las consultas solo miran <code>AMIGO</code>, así que las ocultas quedan fuera de la proyección y de cada consulta. Guardarlas igual permite la falla 2.</p>\n')
add(why('Un tipo de relación para lo visible y otro para lo escondido.', 'No cargar las ocultas: más simple, pero no podrías provocar la fuga ni verla.', 'Una consulta sin tipo (<code>-[]-</code>) contaría las ocultas sin que nada falle.'))
add(figure(grafo_fig('fml062s', 'Las dos clases de arista', 'El grafo de juguete con las aristas visibles en línea continua y una escondida en línea punteada.',
                      text(285, 225, 'continua: AMIGO · punteada: OCULTA (no se ve)', 'dg-tiny', 'middle')),
           '<b>Figura ML06.10.</b> La punteada es la pregunta del examen.'))
add(W('python', 'personas/cargar.py', 'Vacía la base, crea la restricción de unicidad y carga los dos grafos por lotes.', '<code>pymk cargar</code>.', 'Los archivos de <code>datos/grafo/</code>.', 'Nodos <code>Persona</code> y relaciones <code>AMIGO</code> y <code>OCULTA</code>.', 'cargar neo4j carpeta',
      ['Abrir el driver.', 'Borrar lo anterior por lotes.', 'Crear los nodos y ponerles la etiqueta de su red.', 'Crear las relaciones de 5 000 en 5 000.', 'Imprimir cuántas quedaron.'],
      [('"""', [('def conectar', 'Un driver por programa; las sesiones salen de él.'), ('def lotes', 'Parte una lista en trozos.'), ('def vaciar', 'Borra en transacciones de 10 000 para no llenar la memoria.')]),
       ('def cargar_red', [('def cargar_red', 'Carga una red entera.'), ('ids = sorted', 'Los nodos son los ids que aparecen en cualquiera de los dos archivos.'), ('UNWIND $ids', 'La etiqueta no puede ir como parámetro, por eso se arma con una f-string desde una lista fija de <code>config.py</code>.'), ('for tipo, aristas', 'Las dos clases de arista.'), ('"UNWIND $pares', 'Los pares viajan como parámetro: la consulta se compila una vez.')]),
       ('def cargar()', [('CREATE CONSTRAINT', 'La restricción también crea el índice que hace rápido el <code>MATCH</code> por id.'), ('grafo.soltar(sesion, red)', 'Las proyecciones de GDS viven en memoria y no se enteran de la recarga: se sueltan antes. Con <code>false</code>, no falla si no existen.')])]))
add(predict('ml06-p-carga'))
add(try_('docker compose up -d --wait\nuv run pymk cargar', 'El primer comando termina cuando los dos contenedores están sanos. <code>cargar</code> imprime una línea por red: facebook debería decir 4 039 personas, 79 411 AMIGO y 8 823 OCULTA; sintetico, 20 005 personas, 198 000 y 22 000. Si el preparado no pudo esconder las 22 000, los números cambian.'))
add(errs([('ServiceUnavailable: Failed to establish connection', 'Neo4j todavía arranca. Espera a <code>docker compose ps</code> con <code>healthy</code>.'),
          ('Neo.ClientError.Security.Unauthorized', 'la contraseña no coincide. Si la cambiaste después del primer arranque, borra el volumen con <code>docker compose down -v</code>.')]))
add(done(['Dos grafos en Neo4j.', 'Las aristas de examen apartadas con otro tipo.'],
         'docker compose exec neo4j cypher-shell -u neo4j -p laboratorio-ml06 "MATCH ()-[r]->() RETURN type(r), count(*) ORDER BY type(r)"',
         'Dos filas, <code>AMIGO</code> y <code>OCULTA</code>, con la suma de las dos redes: 277 411 y 30 823.'))

add(hito(2, 3, 150, 'Candidatos medidos', 'Sabes cuál método acierta más y cuánto cuesta hacerlo sin base de grafos.', [('paso-cypher', 'Cypher y GDS'), ('paso-evaluar', 'Medir'), ('paso-redis', 'Redis')]))

# ---------- paso 3
add(step('paso-cypher', 'Paso 3. Candidatos en Cypher y en GDS',
         step_map('medidas grafo neo4j', 'Los grafos cargados.', 'Listas de candidatos con seis métodos.', 'De preguntar "¿son amigos?" a preguntar "¿quién debería serlo?".', '<a href="#ae-medidas">Tres medidas</a> y <a href="#ae-ppr">la caminata</a>', 'unos 50 min'), ''))
add('<p>Las tres medidas salen de una sola consulta: se cuentan los caminos de dos saltos y se agrupan por candidato. Se escriben primero en Python puro (para poder probarlas sin base) y después en Cypher.</p>\n')
add(why('Calcular las tres medidas en una consulta y elegir con cuál ordenar.', 'La función <code>gds.alpha.linkprediction.adamicAdar</code>, que puntúa de a un par: habría que generar los pares antes.', 'El tope sin orden puede elegir otros vecinos en otra versión de Neo4j: dos corridas coinciden, dos motores no necesariamente.'))
add(figure(flow('fml063s', 'La consulta, de adentro hacia afuera', 'Cuatro cajas: amigos de Ana; para cada uno, hasta tope amigos; sacar a quienes ya son amigos; agrupar por candidato y sumar.',
                [('Mis amigos', 'MATCH a–c'), ('Sus amigos', 'CALL … LIMIT'), ('Quitar', 'NOT EXISTS a–x'), ('Agrupar', 'count y sum')], 'db'),
           '<b>Figura ML06.11.</b> El <code>CALL</code> con <code>LIMIT</code> es el tope: se aplica a cada amigo, no al total.'))
add(W('python', 'personas/medidas.py', 'Calcula vecinos comunes, Adamic-Adar y Jaccard con conjuntos, sin ninguna base.', '<code>listas.py</code> y las pruebas.', 'Los amigos de una persona, las listas de cada amigo y los grados.', 'Un puntaje por candidato.', 'medidas',
      ['Recorrer los amigos de cada intermedio.', 'Saltar a la persona y a sus amigos.', 'Contar y sumar 1 / ln(grado).', 'Ordenar con desempate por id.'],
      [('"""', [('def puntuar', 'La firma: los vecinos pueden venir recortados por el tope, pero los grados son los verdaderos.')]),
       ('    total: dict', [('if x == persona or x in amigos', 'No se sugiere a uno mismo ni a quien ya es amigo.'), ('total[x] = ', 'Un amigo en común más; y su aporte, menor cuanto más popular.')]),
       ('def jaccard', [('def jaccard', 'Los comunes divididos por la unión.'), ('def ordenar', 'El desempate por id hace que dos corridas den la misma lista.')])]))
add(W('python', 'personas/grafo.py', 'Las consultas Cypher y los algoritmos de GDS.', '<code>evaluar.py</code>, <code>comparar.py</code>, <code>servicio.py</code> y <code>fallas.py</code>.', 'Una sesión y una persona.', 'Listas de ids ordenadas.', 'grafo neo4j',
      ['Escribir la consulta de amigos de amigos con tope.', 'Contar cuánto se leería sin tope.', 'Leer amigos y lo popular.', 'Proyectar y soltar grafos de GDS.', 'Llamar a PageRank personalizado y a Node Similarity.'],
      [('"""', [('ORDENES = ', 'Los tres nombres que se pueden pedir; el valor entra en el <code>ORDER BY</code>, así que sale de esta lista y no del usuario.'), ('MATCH (a:Persona {id: $id})-[:AMIGO]-(c', 'Sin flecha: la amistad vale en los dos sentidos.'), ('CALL (a, c)', 'Una subconsulta por cada amigo intermedio.'), ('LIMIT $tope', 'El tope: como mucho tantos amigos de cada uno.')]),
       ('WITH a, c, x', [('WHERE NOT EXISTS', 'Saca a quienes ya son amigos.'), ('count(c) AS comunes', 'Cada fila es un camino a → c → x: contarlos es contar amigos en común.'), ('sum(1.0 / log', '<code>log</code> es el natural; el grado de c se cuenta en el momento.'), ('AS jaccard', 'Comunes dividido por la unión.'), ('CAMINOS = ', 'Cuántos amigos y cuántas aristas leería el segundo salto.')]),
       ('def candidatos', [('def candidatos', 'Elige por cuál columna ordenar.'), ('def caminos', 'La usa la falla 1.'), ('def amigos_de', 'El conjunto de amigos, para filtrar y explicar.')]),
       ('def populares', [('def populares', 'La línea base: las 500 cuentas de mayor grado de la red, sin las que ya son amigas.')]),
       ('def proyectar', [('def proyectar', 'Proyectar es caro: si ya existe, se reutiliza.'), ('relaciones = ', 'Solo <code>AMIGO</code>, y sin dirección.'), ('if con_ocultas:', 'La versión con fuga, para la falla 2.'), ('def soltar', 'Libera la memoria de una proyección.')]),
       ('PPR = """', [('sourceNodes: [a]', 'La caminata vuelve siempre a esta persona.'), ('WHERE x <> a AND score > 0', 'Sin uno mismo, sin ceros y sin amigos.')]),
       ('SIMILITUD = """', [('nodeSimilarity.filtered', 'Compara solo a esta persona contra las demás, por el Jaccard de sus vecinos.'), ('topK: 200', 'Se piden 200 porque muchos de los más parecidos ya son amigos.')]),
       ('def ppr', [('def ppr', 'Ejecuta la consulta y devuelve los ids.'), ('def node_similarity', 'Igual, para Node Similarity.')])]))
add(predict('ml06-p-cypher'))
add(try_('uv run python -c "from personas import cargar, grafo; d=cargar.conectar(); s=d.session(); print(grafo.candidatos(s, 0, \'adamic_adar\')); print(grafo.ppr(s, grafo.proyectar(s, \'facebook\'), 0)); d.close()"',
          'Dos listas de diez ids. Pueden coincidir en algunos y no en otros: miran distancias distintas.'))
add(errs([('Unknown procedure gds.pageRank.stream', 'el plugin no cargó: ver el paso de infraestructura.'), ('Graph already exists with name facebook', 'proyectaste a mano; <code>CALL gds.graph.drop(\'facebook\')</code> en el navegador de Neo4j.')]))

# ---------- paso 4
add(step('paso-evaluar', 'Paso 4. Medir sobre las aristas escondidas',
         step_map('metricas evaluar carpeta neo4j', 'Los candidatos y las aristas apartadas.', 'Un CSV con recall@10 por método e intervalo.', 'Ya se puede decir cuál método es mejor, y con cuánta seguridad.', '<a href="#ae-ocultar">Esconder aristas</a>', 'unos 30 min'), ''))
add('<p>Para una muestra de 200 personas que tienen aristas escondidas, se pide la lista a cada método y se cuenta qué parte de las escondidas apareció. La muestra es la misma para todos, así que las diferencias son pareadas.</p>\n')
add(why('Recall@10 por persona, promediado, con bootstrap.', 'Precisión sobre pares al azar (AUC): mide separar aristas de no aristas, no la lista que la persona ve.', 'Una muestra de 200 es chica: si el intervalo de la diferencia cruza el cero, no puedes afirmar nada.'))
add(figure(flow('fml064s', 'De una persona a un número', 'Las aristas escondidas de la persona, su lista de diez, cuántas coinciden y el promedio entre doscientas.',
                [('Ocultas de Ana', '{Luis, Eva}'), ('Lista de 10', 'contiene Luis'), ('recall', '1 / 2 = 0.5'), ('Promedio', '200 personas')], 'service'),
           '<b>Figura ML06.12.</b> Un ejemplo con dos aristas escondidas.'))
add(W('python', 'personas/metricas.py', 'Recall, precisión, media, intervalo y diferencia pareada.', '<code>evaluar.py</code>, <code>fallas.py</code> y las pruebas.', 'Listas y conjuntos.', 'Números entre 0 y 1.', 'evaluar',
      ['Contar aciertos sobre las ocultas.', 'Repetir la media con muestras con reemplazo.', 'Restar persona por persona antes de remuestrear.'],
      [('"""', [('def recall', 'De las escondidas, qué parte está en la lista.'), ('def precision', 'De la lista, qué parte está escondida.')]),
       ('def intervalo', [('def intervalo', '2 000 muestras con reemplazo y los percentiles 2.5 y 97.5.'), ('def diferencia', 'Resta por persona: quita la variación entre personas. <code>strict=True</code> falla si las listas no coinciden en largo.')])]))
add(W('python', 'personas/evaluar.py', 'Mide seis métodos sobre la misma muestra y guarda un CSV.', '<code>pymk evaluar</code> y <code>fallas.py</code>.', 'La red, las aristas ocultas y la base.', 'Una tabla en pantalla y <code>datos/informe/*.csv</code>.', 'evaluar metricas carpeta',
      ['Agrupar las ocultas por persona.', 'Elegir la muestra con semilla.', 'Pedir la lista a cada método.', 'Calcular recall, intervalo y diferencia contra lo popular.'],
      [('"""', [('METODOS = ', 'Lo popular primero: es la referencia.'), ('def ocultas_por_persona', 'Cada arista escondida cuenta para sus dos extremos.'), ('def muestra', 'Ordenar antes de elegir hace que la semilla baste.')]),
       ('def lista_de', [('def lista_de', 'Un nombre por método, una función por nombre.')]),
       ('def medir', [('def medir', 'El mismo recorrido para medir y para provocar la fuga.'), ('nombre = grafo.proyectar', 'La proyección se hace una vez, no por persona.')]),
       ('def informe', [('base = filas["popular"]', 'La línea base contra la que se resta.'), ('config.INFORME.mkdir', 'El CSV queda para comparar corridas.'), ('metricas.diferencia', 'La diferencia pareada con su intervalo.')])]))
add(predict('ml06-p-evaluar'))
add(try_('uv run pymk evaluar\nuv run pymk evaluar --red sintetico', 'Seis líneas, una por método, y <code>guardado en datos/informe/…</code>. La primera, <code>popular</code>, tiene diferencia +0.0000 contra sí misma. Anota tus números en la tabla de <a href="#comprueba-informe">el informe</a>: esta guía no publica ninguno porque no la ejecutó.'))
add(errs([('falta datos/grafo/facebook-ocultas.tsv', 'corre <code>uv run pymk preparar</code>.'), ('ZeroDivisionError en recall', 'pediste una persona sin aristas escondidas; <code>evaluar.py</code> solo mide las que tienen.')]))

# ---------- paso 5
add(step('paso-redis', 'Paso 5. La misma consulta sin base de grafos',
         step_map('listas comparar medidas redis', 'Las aristas visibles en archivos.', 'La misma sugerencia desde Redis, con sus latencias.', 'Los saltos pasan de la base a tu código.', '<a href="#ae-redis">Listas en Redis</a>', 'unos 30 min'), ''))
add(why('Un conjunto de Redis por persona y los saltos en Python.', 'Cargar listas en la memoria del proceso: más rápido, pero cada réplica tendría su copia y habría que invalidarlas.', 'Una amistad nueva que llega a una base y no a la otra (falla 4).'))
add(figure(flow('fml065s', 'La consulta en Redis en dos viajes', 'Primer viaje: los amigos. Segundo viaje en tubería: el grado y los amigos de cada uno. Luego Python puntúa y ordena.',
                [('SMEMBERS', 'mis amigos'), ('Tubería', 'SCARD + SRANDMEMBER'), ('puntuar()', 'en Python'), ('ordenar()', 'los 10')], 'cache'),
           '<b>Figura ML06.13.</b> <code>SRANDMEMBER clave tope</code> es el tope de Redis: con menos elementos, los devuelve todos.'))
add(W('python', 'personas/listas.py', 'Carga los conjuntos de amigos en Redis y calcula los candidatos desde ellos.', '<code>pymk listas</code>, <code>comparar.py</code> y <code>fallas.py</code>.', 'Las aristas visibles.', 'Listas de ids, con las tres medidas.', 'listas redis medidas',
      ['Borrar las listas viejas y cargar las nuevas en las dos direcciones.', 'Leer mis amigos.', 'Traer grados y listas en una sola ida.', 'Puntuar y ordenar en Python.'],
      [('"""', [('def conectar', '<code>decode_responses</code> devuelve texto en lugar de bytes.'), ('def clave', 'El nombre del conjunto de una persona.')]),
       ('def cargar', [('def cargar', 'Solo las visibles: Redis tampoco ve las ocultas.'), ('r.delete', 'Borra las listas anteriores por páginas, sin <code>KEYS</code>, que bloquearía.'), ('tubo.sadd(clave(b), a)', 'Las dos direcciones se escriben juntas.')]),
       ('def _paginas', [('def _paginas', '<code>SCAN</code> recorre las claves sin detener el servidor.'), ('def _conjuntos', 'De texto a enteros.')]),
       ('def candidatos', [('def candidatos', 'La misma firma que la de Neo4j, con la sesión cambiada por el cliente.'), ('tubo.srandmember', 'El tope: una muestra de tope amigos.'), ('grados = dict', 'Las respuestas vienen intercaladas: grado, lista, grado, lista.')]),
       ('    if metodo == "comunes"', [('raise ValueError', 'Los métodos de GDS no existen en Redis.')]),
       ('def _jaccard', [('def _jaccard', 'Jaccard necesita el grado de cada candidato: otra tubería.')])]))
add(W('python', 'personas/comparar.py', 'Mide las dos versiones con las mismas personas.', '<code>pymk comparar</code> y <code>fallas.py</code>.', 'La red y el tope.', 'p50, p99 y cuántas listas coinciden.', 'evaluar neo4j redis',
      ['Elegir las mismas 100 personas.', 'Cronometrar cada versión por persona.', 'Imprimir percentiles y coincidencias.'],
      [('"""', [('def percentil', 'El valor por debajo del cual cae la fracción p.'), ('def cronometrar', 'Devuelve el resultado y los milisegundos.')]),
       ('def comparar', [('def comparar', 'Mide una red a la vez.'), ('iguales += a == b', 'Dos listas son iguales solo si tienen los mismos ids en el mismo orden.'), ('nombre = ', 'El rótulo dice si hubo tope.')])]))
add(predict('ml06-p-redis'))
add(try_('uv run pymk listas\nuv run pymk comparar --sin-tope\nuv run pymk comparar', 'Sin tope, las dos hacen la misma cuenta y deberían coincidir en 100 de 100: si no, revisa los desempates. Con tope pueden diferir, porque Neo4j y <code>SRANDMEMBER</code> eligen vecinos distintos. Los milisegundos son tuyos.'))
add(errs([('ConnectionError: Error 111 connecting to 127.0.0.1:56379', 'Redis no está arriba: <code>docker compose up -d --wait</code>.'), ('ValueError: método desconocido: ppr', 'PageRank no tiene versión en Redis; usa <code>--metodo adamic_adar</code>.')]))
add(done(['Seis métodos medidos con intervalos.', 'La misma consulta en dos almacenes.'], 'uv run pymk evaluar && uv run pymk comparar --sin-tope', 'Seis líneas de recall, dos de latencia y <code>listas idénticas</code> cerca de 100 de 100. Si falta alguna, es un empate: Neo4j y Python suman los mismos decimales en otro orden y el último dígito puede cambiar.'))

add(hito(3, 3, 90, 'Sugerencias que se pueden mostrar', 'Hay una API con filtros probados.', [('paso-reglas', 'Privacidad'), ('paso-api', 'Servicio y API')]))

# ---------- paso 6
add(step('paso-reglas', 'Paso 6. Las reglas de privacidad',
         step_map('reglas redis tests', 'Una lista puntuada.', 'La misma lista, sin lo que no se puede mostrar.', 'El puntaje ya no decide solo.', '<a href="#ae-privacidad">Lo que no se puede mostrar</a>', 'unos 30 min'), ''))
add(why('Funciones puras para las reglas y un almacén aparte, con dos versiones (memoria y Redis).', 'Filtrar dentro de la consulta Cypher: el filtro quedaría en una de las dos fuentes y no se podría probar sin base.', 'Guardar un bloqueo en una sola dirección (falla 3), o nombrar en la explicación a alguien que oculta su lista.'))
add(figure(flow('fml066s', 'Lo que guarda Redis para las reglas', 'Cuatro conjuntos: bloqueos, rechazos, listas privadas y lo mostrado hoy.',
                [('bloqueo:1', '{2}'), ('rechazo:1', '{7}'), ('privados', '{3}'), ('mostrados:1:día', '{2, 5}')], 'cache'),
           '<b>Figura ML06.14.</b> Las estructuras de las reglas. El bloqueo de 1 a 2 también escribe <code>bloqueo:2 → {1}</code>.'))
add(W('python', 'personas/reglas.py', 'Decide qué candidatos se pueden mostrar y qué amigos en común se pueden nombrar, y guarda los bloqueos, rechazos y el cupo.', '<code>servicio.py</code> y las pruebas.', 'Candidatos y lo que se sabe de la persona.', 'Una lista filtrada.', 'reglas redis',
      ['Definir lo que sabe el servicio de una persona.', 'Filtrar por bloqueo, rechazo y uno mismo.', 'Quitar de la explicación a los privados y bloqueados.', 'Guardar en memoria o en Redis con el mismo contrato.', 'Contar el cupo sin contar dos veces.'],
      [('"""', [('class Reglas', 'Tres conjuntos: bloqueados, rechazados y listas privadas.'), ('def permitido', 'La regla de un candidato.'), ('def filtrar', 'Conserva el orden del puntaje.'), ('def explicar', 'Solo se nombran los amigos en común que no ocultan su lista ni están bloqueados.')]),
       ('class MemoriaReglas', [('def bloquear', 'Siempre las dos direcciones.'), ('def rechazar', 'Lo mismo para "no me interesa".')]),
       ('    def leer(self', [('def leer', 'Devuelve copias: quien lee no puede cambiar el almacén.'), ('def reservar', 'Lo ya mostrado hoy no vuelve a contar; lo nuevo entra mientras haya cupo.')]),
       ('class RedisReglas', [('def _par', 'Las dos direcciones en una transacción: o quedan las dos, o ninguna.')]),
       ('def rechazar', [('def rechazar', 'Igual que bloquear, con otro prefijo.')]),
       ('def reservar', [('llave = f"mostrados', 'Una clave por persona y por día. El día se pregunta en cada reserva: si se guardara al arrancar, el cupo no se renovaría mientras la API siga viva.'), ('tubo.expire', 'Vence sola a los dos días.')])]))
add(predict('ml06-p-reglas'))
add(try_('uv run pytest tests/test_reglas.py -q', '<code>5 passed</code>, sin Docker.'))
add(errs([('assert [2, 3] == [3]', 'el bloqueo se guardó en una sola dirección en la versión que tocaste.'), ('assert [3, 4] == [4]', '<code>explicar</code> no está restando los privados.')]))

# ---------- paso 7
add(step('paso-api', 'Paso 7. El servicio y la API',
         step_map('servicio api curl reglas', 'Candidatos y reglas.', 'Una API que sugiere, bloquea y rechaza.', 'Todo lo anterior queda detrás de tres rutas.', '<a href="#ae-privacidad">Lo que no se puede mostrar</a>', 'unos 30 min'), ''))
add(why('El servicio pide 5 × k candidatos, filtra, recorta por cupo y explica.', 'Pedir solo k: los filtros dejarían listas cortas.', 'Una persona con más de 4 × k bloqueos verá menos de k: se prefiere antes que leer sin límite.'))
add(figure(flow('fml067s', 'Una petición, en orden', 'Leer reglas, pedir candidatos, filtrar y recortar, reservar el cupo y explicar.',
                [('leer reglas', 'Redis'), ('50 candidatos', 'Neo4j'), ('filtrar', '10 quedan'), ('cupo y explicar', 'amigos en común')], 'service'),
           '<b>Figura ML06.15.</b> Con k = 10 se piden 50.'))
add(W('python', 'personas/servicio.py', 'Une la fuente de candidatos con las reglas.', '<code>api.py</code>, <code>cli.py</code> y <code>fallas.py</code>.', 'Una persona, k y el método.', 'Sugerencias con los amigos en común.', 'servicio reglas neo4j redis',
      ['Leer las reglas de la persona.', 'Pedir de más, filtrar y recortar.', 'Reservar el cupo.', 'Explicar con lo que se puede nombrar.'],
      [('"""', [('class Servicio', 'Recibe la fuente y el almacén: en las pruebas son de juguete.'), ('crudos = ', 'Se piden cinco veces más.'), ('salen = ', 'El cupo del día.')]),
       ('        mios = ', [('comun = mios', 'La intersección de las dos listas; después se filtra lo que no se puede nombrar.')]),
       ('class FuenteNeo4j', [('def candidatos', 'PPR necesita su proyección; las medidas van por Cypher.'), ('red = ', 'El id dice de qué red es la persona.')]),
       ('def real', [('def real', 'Arma el servicio de verdad, con la fecha de hoy para el cupo.')])]))
add(W('python', 'personas/api.py', 'Las rutas, la validación y la dependencia que se reemplaza en las pruebas.', 'uvicorn.', 'Peticiones HTTP.', 'JSON.', 'api servicio curl',
      ['Crear la app y la dependencia del servicio.', 'Validar k, método y el cuerpo.', 'Sugerir, bloquear y rechazar.'],
      [('"""', [('@lru_cache', 'El servicio se crea una vez, en la primera petición.'), ('class Otro', 'El cuerpo de los <code>POST</code>: un id no negativo.'), ('def distintos', 'Bloquearse a uno mismo no tiene sentido.')]),
       ('@app.get("/salud")', [('@app.get("/salud")', 'Dice que la API está viva; no toca las bases.'), ('k: int = Query', 'FastAPI rechaza lo que no está en el rango, antes de entrar.')]),
       ('@app.post("/v1/usuarios/{persona}/bloqueos"', [('def bloquear', 'Un 201 cuando se guardó.'), ('def rechazar', 'La misma forma para rechazar.')])]))
add(predict('ml06-p-api'))
add(try_('uv run pymk servir\n# en otra terminal\ncurl -s "http://127.0.0.1:8000/v1/usuarios/0/sugerencias?k=3"',
         'Un JSON con hasta tres ids y sus amigos en común. Repetir el mismo pedido devuelve los mismos ids: ya estaban contados en el cupo.'))
add(errs([('{"detail": "Internal Server Error"}', 'Neo4j o Redis están caídos; mira la terminal de uvicorn.'), ('[] en sugerencias', 'la persona no existe en el grafo o agotó su cupo de 20 del día.')]))
add(done(['La API sugiere con filtros.', 'Bloqueos y rechazos en las dos direcciones.', 'Cinco reglas probadas sin base.'],
         'curl -s -X POST http://127.0.0.1:8000/v1/usuarios/0/bloqueos -H "Content-Type: application/json" -d \'{"otro": 0}\' -o /dev/null -w "%{http_code}\\n"',
         '<code>422</code>: nadie se bloquea a sí mismo.'))
