# ML09, parte 2: endpoints, dependencias, infraestructura y los tres hitos.


_block = Walk.block


def _block_corto(self, src, keys, after='', gap=0):
    """Parte los bloques de más de 26 líneas, cortando de preferencia antes de una línea en blanco o una definición."""
    ls, keys = src.strip('\n').split('\n'), list(keys)
    while len(ls) > 26:
        def nota(i):
            t = ls[i].strip()
            return 3 if t == '' else 2 if t.startswith(('def ', 'async def ', 'class ', '@app', '# ')) else 1
        validos = [i for i in range(8, 27) if ls[i - 1].strip() != '@']
        corte = max(validos, key=lambda i: (nota(i), i))
        cabeza, ls = ls[:corte], ls[corte:]
        g = 0
        while cabeza and cabeza[-1] == '':
            cabeza.pop()
            g += 1
        while ls and ls[0] == '':
            ls.pop(0)
            g += 1
        n = sum(1 for x in cabeza if x.strip() == '@')
        _block(self, '\n'.join(cabeza), keys[:n], '', g)
        keys = keys[n:]
    return _block(self, '\n'.join(ls), keys, after, gap)


Walk.block = _block_corto


def W(lang, path, que, quien, entra, sale, where, pseudo, plan):
    return Walk(lang, path, que, quien, entra, sale, where, pseudo).from_file(rd(path), plan).html()


def PY(path, que, quien, entra, sale, where, pseudo, plan):
    return W('python', path, que, quien, entra, sale, where, pseudo, plan)


def pred(sid, cmd, expect, errores=None):
    s = predict(f'ml09-p-{sid}') + try_(cmd, expect)
    return s + (errs(errores) if errores else '')


# ---------------------------------------------------------------- endpoints
add('<h2 id="endpoints">Los endpoints</h2>\n')
add(table(['Comando', 'Qué hace'], [
    ['<code>uv run feed descargar</code>', 'Baja MovieLens small y comprueba su suma MD5.'],
    ['<code>uv run feed preparar</code>', 'Calcula vecinos ítem a ítem y vectores por película con el primer 70&#8239;% de los eventos.'],
    ['<code>uv run feed entrenar</code>', 'Entrena <code>ranker-v1</code> y <code>ranker-v2</code> con el tramo del 70 al 85&#8239;%. Con <code>--romper</code>, v2 aprende etiquetas al azar.'],
    ['<code>uv run feed evaluar</code>', 'Recall de los candidatos y NDCG@10 de cada modelo contra lo popular, con intervalos.'],
    ['<code>uv run feed cargar</code>', 'Vacía Redis y lo llena con el estado del primer 85&#8239;%.'],
    ['<code>uv run feed topico</code>, <code>consumir</code>', 'Crea el tópico <code>eventos</code> y corre el consumidor.'],
    ['<code>uv run feed reproducir --eventos 2000</code>', 'Publica los primeros eventos del último tramo.'],
    ['<code>uv run feed servir</code>', 'La API en <code>127.0.0.1:8000</code>.'],
]))
add('''<div class="endpoint">
  <div class="ep-head"><span class="ep-method" data-m="GET">GET</span><code class="ep-path">/v1/feed</code></div>
  <p class="ep-desc">La página de una persona. Parámetros: <code>user_id</code> (1 o más) y <code>k</code> (de 1 a 50, por defecto 10).</p>
  <div class="ep-body">
    <p class="ep-sec">Respuesta 200, con la forma que arma <code>servicio.py</code></p>
<pre data-lang="json"><code>{
  "user_id": 1,
  "fuente": "popular",
  "version": "v1",
  "degradadas": [{"etapa": "ranker", "motivo": "timeout"}],
  "ms": {"features": …, "candidatos.popular": …, "ranker": …},
  "total_ms": …,
  "items": [{"movie_id": …, "titulo": "…", "fuentes": ["popular"], "puntaje": …}]
}</code></pre>
    <p class="ep-sec">Códigos de respuesta</p>
    <ul class="ep-responses">
      <li><span class="st st--2xx">200</span><span>Siempre que la API esté viva, aunque haya etapas degradadas. <code>fuente</code> es <code>ranker</code>, <code>popular</code> (sin ranker) o <code>popular_local</code> (sin candidatos).</span></li>
      <li><span class="st st--4xx">422</span><span><code>user_id</code> o <code>k</code> fuera de rango.</span></li>
    </ul>
  </div>
</div>
<div class="endpoint">
  <div class="ep-head"><span class="ep-method" data-m="POST">POST</span><code class="ep-path">/v1/eventos</code></div>
  <p class="ep-desc">Publica lo que alguien hizo. <code>event_id</code> es opcional; si el cliente reintenta, tiene que mandar el mismo.</p>
  <div class="ep-body">
    <p class="ep-sec">Request</p>
<pre data-lang="json"><code>{"user_id": 1, "movie_id": 318, "rating": 5.0, "event_id": "a1"}</code></pre>
    <p class="ep-sec">Códigos de respuesta</p>
    <ul class="ep-responses">
      <li><span class="st st--2xx">202</span><span>Redpanda confirmó el mensaje. Las features cambian cuando el consumidor lo aplica, no antes.</span></li>
      <li><span class="st st--4xx">422</span><span>Falta un campo o <code>rating</code> no está entre 0.5 y 5.</span></li>
      <li><span class="st st--5xx">503</span><span>El broker no confirmó en 2&#8239;s. Se reintenta con el mismo <code>event_id</code>.</span></li>
    </ul>
  </div>
</div>
<div class="endpoint">
  <div class="ep-head"><span class="ep-method" data-m="GET">GET</span><code class="ep-path">/salud</code></div>
  <p class="ep-desc">Modelos cargados, porcentaje del canary, si el corte está abierto y los contadores de fuentes, versiones y degradaciones desde que arrancó.</p>
</div>
''')

# ---------------------------------------------------------------- dependencias
add('<h2 id="dependencias">Dependencias</h2>\n')
add(table(['Dependencia', 'Para qué'], [
    ['<code>numpy</code> 2.5.5, <code>scipy</code> 1.18.1, <code>pandas</code> 3.1.2', 'Matrices, la SVD de los vectores y la partición de los eventos.'],
    ['<code>lightgbm</code> 4.7.0, <code>scikit-learn</code> 1.9.1', 'El ranker. <code>LGBMClassifier</code> es la interfaz de scikit-learn y no funciona sin él.'],
    ['<code>redis</code> 8.2.1', 'El cliente, en versión síncrona (consumidor) y asíncrona (API).'],
    ['<code>confluent-kafka</code> 2.16.2', 'Productor y consumidor para Redpanda.'],
    ['<code>fastapi</code> 0.165.0, <code>uvicorn</code> 0.54.0', 'La API y su servidor.'],
    ['<code>opentelemetry-sdk</code> y <code>opentelemetry-exporter-otlp-proto-http</code> 1.46.2', 'Spans y su envío a Jaeger.'],
    ['<code>httpx</code> 0.29.0', '<code>fallas.py</code> y el <code>TestClient</code>.'],
    ['<code>pytest</code> 9.2.0, <code>fakeredis</code> 2.42.1 (grupo <code>dev</code>)', 'Pruebas sin levantar Redis.'],
]))
add(f'<p>Las versiones se comprobaron en PyPI y en Docker Hub el 28 de diciembre de 2026 {DOC}; k6 2.4.0 es la última publicada ese día. Algunas tienen una versión más nueva: se fijan las mismas que usa el resto de la serie.</p>\n')
add(W('toml', 'pyproject.toml', 'Declara el proyecto, sus dependencias exactas y el comando <code>feed</code>.', '<code>uv sync</code> y <code>uv run</code>.',
      'Nada.', 'Un entorno con Python 3.13.', 'terminal offline api',
      ['Nombrar el proyecto y pedir Python 3.13.', 'Fijar cada dependencia con <code>==</code>.', 'Crear el comando <code>feed</code> y decir dónde están el paquete y las pruebas.'],
      [('[project]', [('"confluent-kafka==', 'El cliente oficial de Confluent; habla con Redpanda porque el protocolo es el de Kafka.'),
                      ('dev = ', 'Solo para pruebas. <code>fakeredis</code> imita Redis en memoria.')]),
       ('[project.scripts]', [('feed = ', '<code>uv run feed</code> llama a <code>main</code> de <code>feed/cli.py</code>.'),
                              ('testpaths', 'pytest busca solo en <code>tests/</code>.')])]))
add(whole('ini', '.gitignore', rd('.gitignore'), 'Deja los datos y el entorno fuera del repositorio.', 'git.', 'Nada.', 'Nada.', 'artefactos'))
add(whole('text', '.python-version', rd('.python-version'), 'Le dice a uv qué Python usar.', 'uv.', 'Nada.', 'Nada.', 'terminal'))
add(try_('uv sync\nuv run python -c "import lightgbm, confluent_kafka; print(\'ok\')"', 'La última línea es <code>ok</code>. <code>uv sync</code> necesita que exista la carpeta <code>feed/</code> con un <code>__init__.py</code> vacío: <code>touch feed/__init__.py</code>.'))
add(errs([('Unable to determine which files to ship inside the wheel', 'falta la carpeta <code>feed/</code> o su <code>__init__.py</code>.'),
          ('OSError: libgomp.so.1: cannot open shared object file', 'en Linux mínimo, LightGBM necesita la librería de OpenMP: instala <code>libgomp1</code>.')]))

# ---------------------------------------------------------------- infraestructura
add('<h2 id="infraestructura">La infraestructura</h2>\n')
add(code('bash', '''ml09-feed/
├── .python-version, .gitignore, pyproject.toml, compose.yaml
├── carga.js            la carga con k6
├── fallas.py           medir, viral y canary
├── feed/
│   ├── __init__.py     vacío
│   ├── config.py       rutas, direcciones y presupuesto
│   ├── datos.py, offline.py, features.py, candidatos.py, reranking.py
│   ├── ranker.py, entrenar.py, evaluar.py
│   ├── tienda.py, cargar.py, eventos.py
│   ├── etapas.py, servicio.py
│   └── observa.py, api.py, cli.py
└── tests/              conftest.py y seis archivos de prueba'''))
add(W('yaml', 'compose.yaml', 'Levanta Redpanda, Redis y Jaeger, con puertos solo locales y un healthcheck cada uno.', '<code>docker compose up -d --wait</code>.',
      'Las imágenes, fijadas por versión.', 'Tres servicios sanos.', 'redis redpanda jaeger',
      ['Nombrar el proyecto para que no choque con otros.', 'Redpanda en modo de desarrollo, un núcleo y 1&#8239;GB, anunciando dos direcciones: una para la red de Docker y otra para tu máquina.',
       'Redis sin persistencia.', 'Jaeger con el receptor OTLP y la interfaz web.'],
      [('name:', []), ('  # El log de eventos', [('--mode=dev-container', 'Ajustes para un contenedor local, no para producción.'),
                  ('--advertise-kafka-addr', 'La dirección que el broker le dice al cliente que use. Desde tu máquina tiene que ser <code>127.0.0.1:19092</code>; si anunciara <code>redpanda:9092</code>, el cliente no podría resolverla.'),
                  ('rpk cluster health', 'El contenedor está sano cuando el clúster lo está.')]),
       ('  # El feature store', [('--save', 'Sin snapshots ni AOF: el estado se rehace con <code>feed cargar</code>.'),
                                  ('"127.0.0.1:56379', 'Un puerto alto para no chocar con un Redis que ya tengas. <code>config.py</code> usa el mismo.'),
                                  ]), ('  # Recibe los traces', [('"127.0.0.1:54318', 'El puerto OTLP que usa <code>config.OTLP</code>.'),
                                  ('13133', 'El endpoint de salud de Jaeger 2.')])]))
add(try_('docker compose up -d --wait\ndocker compose ps', 'Los tres servicios aparecen <code>healthy</code>. La interfaz de Jaeger abre en <code>http://127.0.0.1:56686</code>.'))
add(errs([('port is already allocated', 'otro proceso usa el puerto: cambia el de la izquierda en <code>compose.yaml</code> y el mismo número en <code>config.py</code> o en su variable.')]))
add(PY('feed/config.py', 'Junta rutas, direcciones y perillas.', 'Todos los módulos.', 'Variables de entorno opcionales.', 'Constantes.', 'api offline',
       ['Definir las carpetas de datos.', 'Leer las direcciones de cada servicio, con los puertos de <code>compose.yaml</code> por defecto.',
        'Fijar los cortes de tiempo y los tamaños.', 'Repartir los 200&#8239;ms y dejar las perillas de las fallas apagadas.'],
       [('"""', [('REDIS_URL = ', 'El 56379 del compose.'), ('KAFKA = ', 'El 19092.'), ('OTLP = ', 'El 54318, con la ruta que espera OTLP sobre HTTP.')]),
        ('SEMILLA', [('CORTE_ARTEFACTOS', 'Hasta el 70&#8239;% de los eventos se construyen vecinos y vectores.'),
                     ('POR_FUENTE', 'Cada fuente aporta hasta 100 candidatos: la unión tiene como mucho 300.'),
                     ('PRESUPUESTO_MS', 'La tabla del presupuesto. <code>test_el_presupuesto_suma_el_total</code> la vigila.'),
                     ('RANKER_DEMORA_MS', 'Una demora artificial dentro del hilo del ranker, para la falla 2.'),
                     ('CACHE_LOCAL_S', 'El caché de la clave caliente.')])]))

# ---------------------------------------------------------------- paso a paso
add('<h2 id="pasos">El paso a paso</h2>\n')
add(hito(1, 3, 240, 'Datos, artefactos y un ranker medido', 'Sin Docker todavía: todo corre en un proceso de Python y termina con un número contra la línea base.',
         [('paso-datos', 'Paso 1: datos'), ('paso-offline', 'Paso 2: vecinos y vectores'), ('paso-features', 'Paso 3: features'),
          ('paso-candidatos', 'Paso 4: candidatos y re-ranking'), ('paso-ranker', 'Paso 5: el ranker')]))

# ---------- 1 datos
add(step('paso-datos', 'Paso 1: los datos, partidos por tiempo', step_map('offline artefactos', 'El zip de GroupLens.', 'Eventos en orden y tres tramos.', 'Aparece <code>datos/crudo/</code>.', '<a href="#ae-eventos">Evento</a>', 'unos 25 min'),
    why('Tres tramos globales por tiempo: 70&#8239;% para artefactos, 15&#8239;% para entrenar el ranker y 15&#8239;% como tráfico.',
        'Partir por persona, como en ML00: el modelo de una persona vería el futuro de las demás a través de los vecinos.',
        'El último tramo trae personas y películas que no existían antes: hay que probar el arranque en frío, no esconderlo.')
    + figure(flow('fml09h1', 'Los tres tramos', 'De los eventos ordenados, el primer 70 por ciento construye artefactos, del 70 al 85 entrena el ranker y el último 15 es el tráfico.',
                  [('0 a 70 %', 'vecinos y vectores'), ('70 a 85 %', 'ejemplos del ranker'), ('85 a 100 %', 'tráfico y evaluación')], 'db'), '<b>Figura ML09.13.</b> Cada tramo solo ve lo anterior.')
    + PY('feed/datos.py', 'Descarga MovieLens small, lo convierte en eventos ordenados y lo parte.', '<code>cli.py</code> y la API, para los títulos.',
         'El zip y su <code>.md5</code>.', 'Un DataFrame de eventos, las películas y los tres tramos.', 'offline artefactos',
         ['Bajar el zip y su suma, comparar y extraer dos CSV.', 'Leer los ratings como eventos ordenados por hora, usuario y película.', 'Leer las películas con sus géneros.', 'Cortar por posición.'],
         [('"""', [('zip_bytes = ', 'La descarga. Es el único momento en que la guía sale a Internet por datos.'),
                   ('if real not in esperado', 'Si la suma publicada no contiene la calculada, no se extrae nada.'),
                   ('z.read(', 'Se leen solo dos nombres concretos: nada de extraer todo el zip.')]),
          ('def eventos', [('sort_values', 'El orden es la base de todo lo demás: con el desempate, dos corridas dan el mismo orden.'),
                           ('generos = []', 'MovieLens marca las películas sin género con un texto entre paréntesis.'),
                           ('return e.iloc', 'Tres rebanadas sin solaparse.')])])
    + pred('datos', 'uv run feed descargar', 'Imprime <code>listo en …/datos/crudo</code> (el comando existe cuando escribas <code>cli.py</code> en el paso 10; mientras tanto, usa <code>uv run python -c "from feed import datos; datos.descargar()"</code>).',
           [('ValueError: la suma no coincide', 'la descarga se cortó o el servidor cambió el archivo: repite el comando.')])))

# ---------- 2 offline
add(step('paso-offline', 'Paso 2: lo que se calcula fuera de línea', step_map('offline artefactos', 'El primer 70&#8239;% de los eventos.', '<code>vecinos.json</code> y <code>vectores.npz</code>.', 'Dos fuentes de candidatos quedan precalculadas.', '<a href="#ae-caliente">Precalcular</a>', 'unos 40 min'),
    why('Vecinos y vectores se calculan antes y se leen en la request.', 'Calcular la similitud al pedir: con 9&#8239;000 películas son decenas de millones de operaciones por request.',
        'Lo precalculado envejece: una película nueva no tiene vecinos ni vector hasta la próxima corrida (<a href="' + M50 + '#precalcular">M50</a>).')
    + figure(flow('fml09h2', 'De los eventos a dos artefactos', 'Los positivos forman una matriz de usuarios por películas. De ella salen los cosenos entre columnas, y por SVD un vector por película.',
                  [('Positivos', 'rating ≥ 4'), ('Matriz', 'usuarios × películas'), ('Cosenos', '50 vecinos'), ('SVD', '32 números')], 'gpu'), '<b>Figura ML09.14.</b> La SVD truncada es el vector más barato que funciona; ML04 lo cambia por dos torres.')
    + PY('feed/offline.py', 'Construye la matriz, los vecinos y los vectores, y los guarda.', '<code>cli.py</code>, <code>entrenar.py</code> y la API.',
         'El tramo de artefactos.', 'Dos archivos en <code>datos/artefactos/</code>.', 'offline artefactos',
         ['Armar la matriz dispersa de positivos.', 'Para cada película, quedarse con los 50 cosenos más altos.', 'Factorizar la matriz y normalizar las filas de películas.', 'Guardar y cargar.'],
         [('"""', [('return_inverse', 'Convierte ids dispersos en números de fila y columna seguidos.'), ('m.data[:] = 1.0', 'Un par repetido vale 1, no 2.')]),
          ('def vecinos', [('comunes = ', '<code>comunes[i][j]</code> es cuántas personas tienen como positivas a las dos. Con 9&#8239;000 películas la matriz densa entra en memoria.'),
                           ('cos = comunes', 'Coseno entre columnas binarias, como en ML02. La diagonal de <code>comunes</code> son los totales.'),
                           ('np.fill_diagonal', 'Una película no es vecina de sí misma.')]),
          ('def vectores', [('v0 = ', '<code>svds</code> parte de un vector inicial: fijarlo hace repetible el resultado.'),
                            ('_, _, vt', 'Las filas de <code>vt</code> son direcciones sobre las películas; transpuesta, cada película queda con 32 números.'),
                            ('return (v /', 'Largo 1, para que el producto punto sea un coseno.')]),
          ('def preparar', [('np.savez', 'Los ids y los vectores juntos, para no desalinearlos.'), ('int(k): v', 'JSON guarda las claves como texto: se devuelven a número.')])])
    + pred('offline', 'uv run python -c "from feed import datos, offline; offline.preparar(datos.tramos(datos.eventos())[0])"',
           'Imprime cuántas películas tienen al menos un positivo y cuántos pares hay. Anótalos.')))

# ---------- 3 features
add(step('paso-features', 'Paso 3: una sola definición de las features', step_map('features consumidor offline', 'Un evento, o los dos estados.', 'El estado nuevo, o una fila de ocho números.', 'Entrenar y servir usan el mismo código.', '<a href="#ae-features">Feature store</a>', 'unos 30 min'),
    why('<code>aplicar</code> y <code>fila</code> no saben de Redis ni de pandas: reciben dos objetos.', 'Escribir las features en SQL para entrenar y en Python para servir.',
        'Cambiar una feature sin reentrenar: el modelo recibe otra cosa de la que aprendió.')
    + figure(flow('fml09h3', 'Los dos caminos usan las mismas funciones', 'El consumidor y el repaso llaman a aplicar; la request y el entrenamiento llaman a fila.',
                  [('Consumidor', 'evento en vivo'), ('aplicar', 'cambia estado'), ('fila', 'ocho números'), ('Ranker', 'entrena y sirve')], 'cache'), '<b>Figura ML09.15.</b> El repaso del paso 5 entra por la misma puerta que el consumidor.')
    + PY('feed/features.py', 'Define el estado de una persona y de una película, cómo cambia y qué fila sale.', '<code>entrenar.py</code>, <code>tienda.py</code> y <code>servicio.py</code>.',
         'Un evento o dos estados.', 'Estados actualizados o una fila.', 'features consumidor offline',
         ['Definir los dos estados.', 'Al aplicar un evento, sumar siempre y, si es positivo, mover recientes y géneros.', 'Armar la fila en el orden fijo de <code>NOMBRES</code>.'],
         [('"""', [('NOMBRES = ', 'El orden de las columnas. El modelo lo aprende: cambiarlo exige reentrenar.'), ('recientes: list', 'Hasta 20 positivos, el más nuevo primero: alimenta dos de las tres fuentes.')]),
          ('def aplicar', [('u.vistos.add', 'Todo lo calificado cuenta como visto, guste o no.'),
                           ('u.recientes = ', 'Si ya estaba, pasa al frente en lugar de repetirse.'),
                           ('afinidad = ', 'De los géneros de la película, la fracción mayor de los positivos de la persona.'),
                           ('return [float', 'Ocho números. Los dos últimos dicen qué fuente la trajo.')])])
    + pred('features', 'uv run python -c "from feed import features as f; u, i = f.Usuario(), f.Item(); f.aplicar(u, i, 10, 2.0, [\'Drama\']); print(u.recientes, sorted(u.vistos), i.n, i.positivos)"',
           'Sale <code>[] [10] 1 0</code>: un 2 cuenta como visto y como voto, no como positivo.')))

# ---------- 4 candidatos
add(step('paso-candidatos', 'Paso 4: tres fuentes, filtros y variedad', step_map('candidatos filtros reranking', 'Recientes, populares y vecinos.', 'Una unión sin lo visto y una página variada.', 'Las dos puntas de la request quedan como funciones puras.', '<a href="#ae-degradar">Degradar</a>', 'unos 45 min'),
    why('Tres fuentes distintas que se pisan, unidas y sin repetir.', 'Una sola fuente: lo popular no personaliza, el ítem a ítem no alcanza a quien tiene poca historia.',
        'Si las tres salen de los mismos datos, fallan juntas. Por eso hay una cuarta lista guardada en el proceso.')
    + figure(flow('fml09h4', 'De tres listas a una página', 'Popular, ítem a ítem y vectorial se unen; se quitan las vistas y las retiradas; el ranker ordena; MMR elige 10.',
                  [('Popular', 'hasta 100'), ('Ítem a ítem', 'hasta 100'), ('Vectorial', 'hasta 100'), ('Unión', 'sin repetir'), ('Filtros', 'visto, retirado'), ('MMR', '10 variadas')]), '<b>Figura ML09.16.</b> El embudo de esta guía (<a href="../modules/m42-ml-system-design.html">M42</a>).')
    + PY('feed/candidatos.py', 'Las tres fuentes, la unión y los filtros duros.', '<code>servicio.py</code> y <code>entrenar.py</code>.',
         'Populares, recientes, vecinos y vectores.', 'película → fuentes y puntajes.', 'candidatos filtros',
         ['Recortar lo popular.', 'Sumar los cosenos de los vecinos de cada reciente.', 'Promediar los vectores de lo reciente y buscar los más cercanos.', 'Unir y filtrar.'],
         [('"""', [('total[otro] = ', 'Una película vecina de dos cosas que te gustaron suma dos veces.'), ('mejores = sorted', 'El desempate por id hace repetible la lista.')]),
          ('class Vectorial', [('q = self.v', 'El vector de la persona no se entrena: es el promedio de lo que le gustó.'),
                               ('np.argpartition', 'Encuentra los n mayores sin ordenar todo. Es búsqueda exacta: 9&#8239;000 vectores de 32 caben de sobra en el presupuesto, aunque mídelo.')]),
          ('def mezclar', [('salida.setdefault', 'La película guarda qué fuentes la trajeron: son features del ranker y se devuelven en la respuesta.'),
                           ('if m not in vistos', 'Los filtros duros van antes del ranker, para no gastar cálculo en lo que no se puede mostrar.')])])
    + PY('feed/reranking.py', 'MMR con similitud de géneros.', '<code>servicio.py</code>.', 'La lista ordenada y los géneros.', 'Los k ids de la página.', 'reranking',
         ['Llevar los puntajes a 0..1.', 'Elegir de a uno el que mejor combine relevancia y diferencia con lo ya elegido.'],
         [('"""', [('return len(x & y)', 'Jaccard entre géneros: 1 si son iguales, 0 si no comparten ninguno.')]),
          ('def mmr', [('rel = dict', 'Sin normalizar, un puntaje en otra escala aplastaría la similitud.'),
                       ('return lam * rel', 'La fórmula de <dfn data-term="mmr">MMR</dfn>: con <code>lam=1</code> es el orden del ranker.')])])
    + pred('candidatos', 'uv run python -c "from feed import reranking as r; print(r.mmr([(1, 1.0), (2, 0.9), (3, 0.5), (4, 0.0)], {1: [\'Drama\'], 2: [\'Drama\'], 3: [\'Comedy\']}, 3))"',
           'Sale <code>[1, 3, 2]</code>: la 2 vale 0.63 − 0.3 = 0.33 y la 3, 0.35.')))

# ---------- 5 ranker
add(step('paso-ranker', 'Paso 5: el ranker, entrenado repasando el pasado', step_map('ranker offline artefactos', 'Los tramos de artefactos y de ranker.', '<code>ranker-v1.txt</code> y <code>ranker-v2.txt</code>.', 'Hay un modelo y un número contra la línea base.', '<a href="#ae-canary">Canary</a>', 'unos 60 min'),
    why('Se recorre el tramo en orden: primero se arma la fila con lo que se sabía, después se aplica el evento.', 'Calcular los totales de todo el período y unirlos: es fuga del futuro (<a href="' + M43 + '">M43</a>).',
        'Las negativas son candidatos que la persona no eligió en ese instante, no películas que rechazó. Es una aproximación.')
    + figure(flow('fml09h5', 'El repaso, evento por evento', 'Para cada positivo: pedir candidatos con el estado actual, armar filas, etiquetar, y recién entonces aplicar el evento.',
                  [('Evento', 'un positivo'), ('Candidatos', 'con el estado de antes'), ('Filas', '1 positiva, 4 negativas'), ('Aplicar', 'ahora existe')], 'gpu'), '<b>Figura ML09.17.</b> El orden de las dos últimas cajas es la diferencia entre medir y engañarse.')
    + PY('feed/ranker.py', 'Carga los modelos, puntúa y decide el grupo del canary.', '<code>servicio.py</code> y <code>evaluar.py</code>.', 'Filas y una versión.', 'Un puntaje por fila.', 'ranker',
         ['Derivar un grupo de 0 a 99 del id.', 'Cargar v1, que es obligatorio, y v2 si existe.', 'Puntuar, con la demora artificial si está activada.'],
         [('"""', [('hashlib.sha256', 'No se usa <code>hash()</code> de Python porque cambia en cada proceso.'), ('return "v2" if', 'Sin v2 en disco, todos reciben v1.')]),
          ('class Ranker', [('if not ruta("v1")', 'Sin modelo, la API no arranca: mejor un error claro al inicio.'),
                            ('time.sleep', 'Bloquea el hilo, como lo haría un modelo pesado.'),
                            ('num_threads=1', 'Cada predicción usa un núcleo: el paralelismo lo pone el cupo de la API.')])])
    + PY('feed/entrenar.py', 'Repasa los eventos, arma ejemplos sin fuga y entrena dos modelos.', '<code>cli.py</code> y <code>evaluar.py</code>.', 'Dos tramos, películas y artefactos.', 'Dos modelos en <code>datos/modelos/</code>.', 'offline ranker',
         ['Mantener el mismo estado que Redis, en diccionarios.', 'Aplicar el primer tramo sin generar ejemplos.', 'En el segundo, por cada positivo recuperado, generar una fila positiva y cuatro negativas.', 'Entrenar v1 y v2.'],
         [('"""', [('def aplicar', 'El mismo <code>features.aplicar</code> que usa el consumidor.'), ('def populares', 'El equivalente del <code>ZSET</code> de Redis.')]),
          ('def candidatos_de', [('fuentes = ', 'Las mismas tres fuentes que en la request.')]),
          ('def ejemplos', [('if n % 500', 'La lista popular se refresca cada 500 eventos: recalcularla en cada uno es lento y cambia poco.'),
                            ('if e.movie_id in cands', 'Si ninguna fuente la trajo, el ranker no puede aprender nada de ella: eso lo mide el recall.'),
                            ('neg = rng.choice', 'Cuatro candidatos que no eligió, al azar con semilla.'),
                            ('mem.aplicar(e.user_id', 'Recién aquí el evento pasa a ser pasado.')]),
          ('def ajustar', [('deterministic=True', 'Repetir el entrenamiento da el mismo modelo en la misma máquina.')]),
          ('def entrenar', [('y2 = ', '<code>--romper</code> mezcla las etiquetas de v2: es el modelo malo de la falla 4.'),
                            ('ajustar(x, y2, 200', 'v2 usa el doble de árboles: un candidato que también tarda más.')])])
    + PY('feed/evaluar.py', 'Mide candidatos y modelos sobre el tráfico, contra lo popular.', '<code>cli.py</code>.', 'El tramo de tráfico.', 'Cuatro o más líneas con intervalos.', 'offline ranker',
         ['Repasar el tráfico en orden.', 'Antes de cada positivo, pedir la lista de cada modelo y la popular.', 'Promediar con intervalos por bootstrap y la diferencia pareada.'],
         [('"""', [('return 1.0 / math.log2', 'Con un solo relevante, el NDCG ideal es 1.'), ('medias = a[rng', 'Mil remuestras, como en ML01.')]),
          ('def evaluar', [('res: dict', 'Una lista por cosa medida, con un valor por positivo.'),
                           ('res["candidatos"]', 'Recall de las tres fuentes juntas: el techo de cualquier ranker.'),
                           ('lista = [m for', 'El orden del modelo, sin re-ranking.'),
                           ('a - b for a, b', 'La diferencia pareada: el mismo evento en los dos lados.')])])
    + pred('ranker', 'uv run python -c "from feed import datos, entrenar, evaluar, offline; e = datos.eventos(); b, t, v = datos.tramos(e); p = datos.peliculas(); entrenar.entrenar(b, t, p); import pandas as pd; evaluar.evaluar(pd.concat([b, t]), v, p)"',
           'Primero las filas de entrenamiento; después <code>recall de candidatos</code>, <code>NDCG@10 popular</code>, <code>v1</code> y <code>v2</code> con sus diferencias. Anota los cinco. Si el intervalo de <code>menos popular</code> incluye el 0, el modelo no le gana a contar.')))
add(done(['Los tramos, los vecinos, los vectores y dos rankers en <code>datos/</code>.', 'Un informe contra la línea base con intervalos.'],
         'ls datos/artefactos datos/modelos', 'Aparecen <code>vecinos.json</code>, <code>vectores.npz</code>, <code>ranker-v1.txt</code> y <code>ranker-v2.txt</code>.'))

# ================================================================ hito 2
add(hito(2, 3, 260, 'El camino en línea: Redis, Redpanda y el plazo', 'Las mismas funciones, ahora leyendo de Redis, con reloj y con fallas.',
         [('paso-tienda', 'Paso 6: el feature store'), ('paso-eventos', 'Paso 7: eventos'), ('paso-etapas', 'Paso 8: el plazo'), ('paso-servicio', 'Paso 9: la request')]))

# ---------- 6 tienda


def claves_fig():
    filas = [('Clave', 'Tipo', 'Qué guarda'), ('u:1', 'hash', 'n, suma, recientes, generos'), ('u:1:vistos', 'set', 'ids calificados'), ('i:318', 'hash', 'n, suma, positivos'),
             ('popular', 'sorted set', 'película → positivos'), ('vec:318', 'string JSON', 'sus 50 vecinos'), ('retiradas', 'set', 'ids que no se muestran'), ('evt:x', 'string, 7 días', 'marca de evento aplicado')]
    b = []
    for i, r in enumerate(filas):
        y = 10 + i * 32
        for x, w, t in [(20, 180, r[0]), (210, 160, r[1]), (380, 370, r[2])]:
            b.append(f'<rect class="{"dg-box dg-box--em" if i == 0 else "dg-box"}" x="{x}" y="{y}" width="{w}" height="26" rx="5"/>')
            b.append(text(x + 10, y + 17, t, 'dg-small dg-mono' if i and x == 20 else 'dg-small'))
    return svg('fml09h6', 770, 272, 'Las claves de Redis', 'Tabla de siete claves con su tipo y contenido: usuario, vistos, película, popular, vecinos, retiradas y marcas de eventos.', '\n'.join(b))


add(step('paso-tienda', 'Paso 6: el feature store en Redis', step_map('redis features artefactos', 'El estado repasado del 85&#8239;% de los eventos.', 'Redis lleno y la lista de respaldo.', 'La request tendrá de dónde leer en milisegundos.', '<a href="#ae-features">Feature store</a>', 'unos 40 min'),
    why('Un hash por persona y por película, un sorted set para lo popular y las lecturas en pipeline.', 'Leer las 300 películas candidatas de a una: 300 idas y vueltas no entran en 80&#8239;ms.',
        'Un evento a medias. Por eso la marca y los efectos van en una transacción con <code>WATCH</code>.')
    + figure(claves_fig(), '<b>Figura ML09.18.</b> El esquema de claves.')
    + PY('feed/tienda.py', 'Lee y escribe las claves.', 'El consumidor (síncrono) y la API (asíncrona).', 'Ids o un evento.', 'Estados de <code>features</code>.', 'redis consumidor features',
         ['Convertir hashes en los dos estados.', 'Aplicar un evento en una transacción que mira la marca.', 'Leer usuario, popular, vecinos, retiradas y películas.'],
         [('"""', [('def usuario_de', 'Redis devuelve texto: aquí se convierte a números y conjuntos.'), ('def item_de', 'Una película sin clave es un <code>Item</code> en ceros.')]),
          ('def aplicar_evento', [('p.watch', 'Si la marca o el usuario cambian antes del <code>EXEC</code>, la transacción falla y se reintenta.'),
                                  ('if p.exists', 'El evento ya se aplicó: no se toca nada.'),
                                  ('delta = features.Item()', 'Aplicar sobre una película vacía da exactamente lo que este evento le suma.'),
                                  ('p.multi()', 'Desde aquí, todo o nada.'),
                                  ('p.hincrby', 'Sumas atómicas: dos consumidores pueden tocar la misma película.')]),
          ('class Tienda', [('transaction=False', 'Un pipeline sin transacción: una ida y vuelta para varias lecturas.'),
                            ('zrevrange', 'Los n de mayor puntaje.'), ('mget', 'Los vecinos de todos los recientes, en un comando.')])])
    + PY('feed/cargar.py', 'Vacía Redis, lo llena y guarda la lista de respaldo.', '<code>cli.py</code> y la API, para el respaldo.', 'La historia y las películas.', 'Claves en Redis y <code>popular.json</code>.', 'offline redis artefactos',
         ['Repasar la historia en memoria.', 'Vaciar Redis y escribir usuarios, películas, popular y vecinos.', 'Guardar las 200 más populares en disco.'],
         [('"""', [('r.flushdb()', 'Borra la base entera de este Redis, marcas incluidas. No apuntes <code>FEED_REDIS</code> a un Redis con datos que te importen.'),
                   ('p.execute()', 'Una sola ida con miles de comandos.'), ('respaldo = mem.populares', 'La red de seguridad para cuando no haya Redis.')])])
    + pred('tienda', 'uv run python -c "from feed import cargar, cli, datos; import pandas as pd; b, t, v = datos.tramos(datos.eventos()); cargar.cargar(cli.cliente(), pd.concat([b, t]), datos.peliculas())"\ndocker compose exec redis redis-cli ZREVRANGE popular 0 2 WITHSCORES',
           'Primero cuántas personas y películas cargó; después tres ids con sus positivos. (<code>cli.py</code> llega en el paso 10; puedes correr esto al terminarlo.)')))

# ---------- 7 eventos
add(step('paso-eventos', 'Paso 7: productor y consumidor', step_map('redpanda consumidor redis', 'Eventos JSON.', 'Features actualizadas.', 'Lo que hace la persona llega a la siguiente request.', '<a href="#ae-eventos">Idempotencia</a>', 'unos 40 min'),
    why('Confirmar después de aplicar y deduplicar por <code>event_id</code>.', 'Confirmar antes: si el proceso muere, el evento se pierde sin rastro.',
        'El consumidor se atrasa y las features envejecen: se mide con el lag del grupo (<a href="../modules/m07-mensajeria.html">M07</a>).')
    + figure(flow('fml09h7', 'El camino de un evento', 'La API o el comando reproducir publican en Redpanda con la persona como clave; el consumidor valida, aplica en Redis y confirma.',
                  [('Publicar', 'clave = persona'), ('Partición', '3 en el tópico'), ('Validar', 'o descartar'), ('Aplicar', 'una vez'), ('Confirmar', 'offset')], 'queue'), '<b>Figura ML09.19.</b> El mensaje mal formado se confirma y se descarta: reintentarlo lo trabaría para siempre.')
    + PY('feed/eventos.py', 'Crea el tópico, publica y consume.', '<code>cli.py</code> y <code>api.py</code>.', 'Diccionarios o mensajes.', 'Mensajes en el tópico y cambios en Redis.', 'redpanda consumidor api',
         ['Validar la forma de un evento.', 'Crear el tópico de 3 particiones si falta.', 'Publicar con la persona como clave.', 'Consumir, aplicar y confirmar de a uno.'],
         [('"""', [('def validar', 'Lo que no cumple la forma levanta <code>ValueError</code> o <code>TypeError</code>.'), ('NewTopic', 'Una sola réplica: es un laboratorio de un nodo.')]),
          ('def productor', [('"acks": "all"', 'El broker confirma cuando el mensaje está escrito en sus réplicas.'),
                             ('key=str', 'La misma persona cae siempre en la misma partición: sus eventos no se adelantan entre sí.'),
                             ('uuid.uuid5', 'El id se calcula del contenido: publicar dos veces el mismo tráfico no cuenta doble.')]),
          ('def consumir', [('"enable.auto.commit": False', 'El offset se confirma a mano.'),
                            ('ev = validar', 'Un evento roto se informa y se salta.'),
                            ('if tienda.aplicar_evento', 'Si Redis falla, la excepción corta el proceso antes de confirmar.'),
                            ('c.commit', 'Recién ahora el grupo avanza.')])])
    + pred('eventos', 'uv run feed topico\nuv run feed consumir   # en otra terminal\nuv run feed reproducir --eventos 500\nuv run feed reproducir --eventos 500',
           'El consumidor informa 500 aplicados; la segunda tanda suma 500 repetidos y 0 aplicados nuevos. Si no tienes <code>cli.py</code> todavía, vuelve a este paso tras el 10.',
           [('KafkaError{code=_TRANSPORT}', 'Redpanda no está arriba o anuncia otra dirección: <code>docker compose ps</code>.'),
            ('Unknown topic or partition', 'corre antes <code>uv run feed topico</code>.')])))

# ---------- 8 etapas
add(step('paso-etapas', 'Paso 8: el plazo, el corte y el cupo', step_map('api features ranker', 'Una corrutina y un nombre de etapa.', 'Su resultado o una degradación anotada.', 'Ninguna etapa puede retener la request.', '<a href="#ae-presupuesto">Presupuesto</a>', 'unos 45 min'),
    why('<code>asyncio.wait_for</code> por etapa, con el límite recortado por lo que queda.', 'Un solo timeout global: al vencer no queda tiempo para responder nada mejor.',
        '<code>wait_for</code> solo corta lo que cede el control. Un cálculo de CPU dentro del bucle no se interrumpe: por eso el ranker va a un hilo.')
    + figure(flow('fml09h8', 'Qué pasa en una etapa', 'Se calcula el límite; si es cero, se anota sin_tiempo; si no, se corre con wait_for; un timeout, un error, un corte abierto o la falta de cupo se anotan y devuelven None.',
                  [('Límite', 'min(etapa, resto)'), ('Correr', 'con wait_for'), ('Falló', 'anotar motivo'), ('Seguir', 'con None')]), '<b>Figura ML09.20.</b> Los cinco motivos: <code>sin_tiempo</code>, <code>timeout</code>, <code>error</code>, <code>corte</code> y <code>sin_cupo</code>.')
    + PY('feed/etapas.py', 'El corte, el cupo y el plazo.', '<code>servicio.py</code>.', 'Fábricas de corrutinas.', 'Resultados, o None con su motivo.', 'api features ranker',
         ['Corte: contar fallos seguidos y abrir por unos segundos.', 'Cupo: restar un lugar al lanzar un hilo y devolverlo cuando termina.', 'Plazo: correr cada etapa con su tope y un span.'],
         [('"""', [('class SinCupo', 'Dos excepciones propias para distinguir motivos.'), ('reloj=time.monotonic', 'El reloj se puede reemplazar en las pruebas.'), ('if self.fallos >= ', 'Se abre al llegar al umbral.')]),
          ('class Cupo', [('if self.libres <= 0', 'No se hace fila: si no hay lugar, se degrada ya.'),
                          ('add_done_callback', 'El lugar vuelve cuando el hilo termina de verdad.'),
                          ('asyncio.shield', 'Sin esto, el timeout cancelaría el futuro, se liberaría el lugar y el hilo seguiría ocupando un núcleo.')]),
          ('class Plazo', [('base = nombre.split', '<code>candidatos.popular</code> usa el límite de <code>candidatos</code>.'),
                           ('limite = min(limite', 'Nunca se le da a una etapa más de lo que queda antes del margen.'),
                           ('except TimeoutError', 'Desde Python 3.11, <code>wait_for</code> levanta el <code>TimeoutError</code> de siempre.'),
                           ('except Exception', 'Cualquier otro fallo degrada; el detalle queda en el span.')])])
    + pred('etapas', 'uv run pytest tests/test_etapas.py -q', 'Copia solo <code>tests/test_etapas.py</code>, del final de la guía: dice <code>5 passed</code>. El archivo de juguetes de las pruebas importa <code>servicio.py</code>, así que cópialo después del paso 9.')))

# ---------- 9 servicio
add(step('paso-servicio', 'Paso 9: la request', step_map('api features candidatos filtros ranker reranking', 'Un id de persona y k.', 'La página, con su fuente y sus tiempos.', 'Las piezas anteriores quedan en orden.', '<a href="#ae-degradar">Degradar</a>', 'unos 50 min'),
    why('Cada etapa tiene su plan B escrito en el mismo lugar donde se la llama.', 'Un <code>try</code> alrededor de todo que devuelva un error 500.',
        'La degradación silenciosa: si nadie mira <code>degradadas</code>, el feed puede pasar semanas sin ranker.')
    + figure(seq('fml09h9', 'Una request con el ranker lento', 'La API pide el usuario a Redis, las tres fuentes en paralelo y las retiradas; el ranker no llega en 80 milisegundos y la API responde con el orden popular.',
                 [('c', 'cliente'), ('a', 'servicio'), ('r', 'Redis'), ('k', 'ranker')],
                 [('c', 'a', 'GET /v1/feed', 'req'), ('a', 'r', 'usuario', 'req'), ('r', 'a', 'hash y vistos', 'res'), ('a', 'r', 'popular y vecinos', 'req'), ('r', 'a', 'listas', 'res'),
                  ('a', 'r', 'retiradas', 'req'), ('a', 'r', 'items candidatos', 'req'), ('a', 'k', 'puntuar en un hilo', 'req'), ('cut', 'pasan 80 ms'), ('a', 'c', '200, fuente popular', 'res')]),
              '<b>Figura ML09.21.</b> El hilo del ranker sigue trabajando después de la respuesta: el cupo lo cuenta.')
    + PY('feed/servicio.py', 'Orquesta las etapas y arma la respuesta.', '<code>api.py</code>.', '<code>user_id</code> y <code>k</code>.', 'Un diccionario con la página.', 'api features candidatos filtros ranker reranking',
         ['Leer las features; sin ellas, seguir con una persona vacía.', 'Pedir las tres fuentes a la vez.', 'Quitar lo visto y lo retirado.', 'Ordenar con el modelo del grupo, o por popularidad, o con la lista guardada.', 'Diversificar y contar.'],
         [('"""', [('self.corte, self.cupo', 'Uno de cada uno por proceso, compartidos por todas las requests.'), ('self.retiradas: set', 'Si Redis cae, se filtra con la última lista conocida.')]),
          ('async def redis', [('if self.corte.abierto', 'Ni siquiera se intenta.'), ('self.corte.resultado', 'En <code>finally</code>: un timeout llega como cancelación y también tiene que contar.')]),
          ('async def populares', [('self.contadores["cache_popular"]', 'Cuántas veces el caché local evitó una lectura.'), ('faltan = ', 'Solo se piden a Redis las películas que no están frescas en el proceso.')]),
          ('async def fuentes', [('asyncio.gather', 'Las tres fuentes corren a la vez: el costo es el de la más lenta, no la suma.'),
                                 ('if l})', 'Una fuente degradada o vacía simplemente no aporta.')]),
          ('async def ordenar', [('filas = [features.fila', 'La misma función que en el entrenamiento.'), ('self.cupo.correr', 'El cálculo sale del bucle de eventos.')]),
          ('async def feed', [('version = ranker', 'La versión se decide antes que nada y viaja en la respuesta.'),
                              ('if nuevas is not None', 'Una lista vacía es una respuesta válida; None es que no hubo respuesta.'),
                              ('if ordenados is None', 'Plan B del ranker.'),
                              ('if not ordenados', 'Plan C: ni candidatos.')]),
          ('            async def diversificar', [('reranking.mmr', 'MMR mira las primeras 3k: diversificar toda la lista no cambia la página.'),
                                                   ('self.contadores.update', 'Lo que <code>/salud</code> muestra.')])])
    + pred('servicio', 'uv run pytest tests/test_servicio.py -q', 'Con las pruebas copiadas, <code>5 passed</code>: el camino completo, ranker lento, Redis caído, película retirada y canary.')))
add(done(['Redis lleno, el consumidor aplicando eventos una sola vez.', 'La request completa, con plan B por etapa.'],
         'docker compose exec redis redis-cli DBSIZE', 'Un número de miles de claves.'))

# ================================================================ hito 3
add(hito(3, 3, 130, 'Servir, mirar y cargar', 'La API, los traces, los comandos y después las fallas.',
         [('paso-api', 'Paso 10: API, traces y comandos')]))
add(step('paso-api', 'Paso 10: API, traces y comandos', step_map('api jaeger terminal clientes', 'El servicio armado.', 'HTTP en el 8000 y spans en Jaeger.', 'El sistema se puede usar y observar.', '<a href="#ae-traces">Traces</a>', 'unos 40 min'),
    why('Todo lo pesado se carga al arrancar y los spans salen en lotes.', 'Cargar el modelo en la primera request: esa persona pagaría segundos.',
        'El <code>POST</code> espera la confirmación del broker en un hilo; a mucho volumen, ese <code>flush</code> por request no alcanza y se agrupan confirmaciones.')
    + figure(flow('fml09h10', 'El arranque de la API', 'Al arrancar: configurar trazas, crear el cliente de Redis con timeouts cortos, cargar vectores, modelo, títulos y respaldo, y crear el productor.',
                  [('Trazas', 'BatchSpanProcessor'), ('Redis', 'timeouts cortos'), ('Modelos', 'v1 y v2'), ('Respaldo', '200 populares'), ('Productor', 'Redpanda')]), '<b>Figura ML09.22.</b> Si falta un archivo, falla aquí y no en la primera request.')
    + whole('python', 'feed/observa.py', rd('feed/observa.py'), 'Configura OpenTelemetry para exportar por OTLP a Jaeger.', '<code>api.py</code>.', '<code>config.OTLP</code>.', 'Un proveedor de trazas.', 'jaeger api')
    + PY('feed/api.py', 'Las tres rutas y el arranque.', '<code>uvicorn</code>.', 'HTTP.', 'JSON.', 'api clientes redpanda',
         ['Al arrancar, cargar todo una vez; al apagar, vaciar el productor y las trazas.', 'Validar parámetros con FastAPI.', 'Publicar el evento en un hilo y exigir confirmación.'],
         [('"""', [('async def ciclo', 'El <i>lifespan</i> de FastAPI corre una vez.'),
                   ('socket_connect_timeout', 'El cliente también tiene sus topes, sin reintentos: un reintento escondido se come el presupuesto.'),
                   ('def servicio', 'Las dependencias separadas permiten reemplazarlas en las pruebas.')]),
          ('class Evento', [('rating: float', 'Los límites se validan antes de publicar.'), ('async def feed', 'La ruta solo delega.'),
                            ('asyncio.to_thread', '<code>flush</code> bloquea: va a otro hilo.'), ('status_code=503', 'No se responde 202 por algo que no quedó escrito.')])])
    + PY('feed/cli.py', 'Los comandos.', 'Tu terminal.', 'El nombre del comando.', 'La acción.', 'terminal offline',
         ['Declarar los comandos y sus opciones.', 'Los que no necesitan eventos, ejecutarlos directo.', 'Para el resto, leer y partir los eventos una vez.'],
         [('"""', [('def cliente', 'El cliente síncrono de Redis.'), ('for nombre in', 'Los comandos sin opciones.')]),
          ('    if a.comando == "descargar"', [('uvicorn.run', 'Solo en <code>127.0.0.1</code> y sin log por request.'),
                                             ('except KeyboardInterrupt', 'Ctrl+C sale limpio del consumidor.'),
                                             ('pd.concat([base, tramo])', 'Redis y la evaluación arrancan con el 85&#8239;% de la historia; el resto es tráfico.')])])
    + pred('api', 'uv run feed servir   # en otra terminal\ncurl -s "http://127.0.0.1:8000/v1/feed?user_id=1&k=5"\ncurl -s http://127.0.0.1:8000/salud',
           'La primera respuesta trae 5 películas, <code>fuente</code> y los milisegundos por etapa. En <code>http://127.0.0.1:56686</code>, el servicio <code>feed-api</code> tiene un trace con un span por etapa. La primera request puede salir degradada: el proceso recién arranca.',
           [('FileNotFoundError: falta …ranker-v1.txt', 'corre <code>uv run feed entrenar</code>.'),
            ('FileNotFoundError: …popular.json', 'corre <code>uv run feed cargar</code>.')])))
add(done(['El feed responde en el 8000 y cada request se ve en Jaeger.', 'Los eventos que mandas cambian lo que ves.'],
         'curl -s -X POST http://127.0.0.1:8000/v1/eventos -H "Content-Type: application/json" -d \'{"user_id": 1, "movie_id": 318, "rating": 5, "event_id": "prueba-1"}\'',
         'Responde <code>{"event_id":"prueba-1"}</code> con código 202. Con el consumidor corriendo, la película 318 deja de salir en el feed de la persona 1.'))
