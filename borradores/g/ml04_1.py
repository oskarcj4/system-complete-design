# ML04, parte 1: objetivos, la excusa con la arquitectura, el viaje corto y Antes de empezar.

add(objectives([
    'Entrenar un modelo de dos torres en PyTorch sobre MovieLens, con negativos dentro del lote y la corrección por frecuencia, y guardar un vector por persona y otro por película.',
    'Construir tres índices de FAISS (exacto, HNSW e IVF-PQ) y medir cada uno contra la búsqueda exacta: recall, latencia por consulta, memoria y tiempo de construcción.',
    'Cargar los mismos vectores en PostgreSQL con pgvector y ver qué cambian <code>hnsw.ef_search</code> y el escaneo iterativo.',
    'Filtrar por stock durante la búsqueda y no después, y comprobar con un filtro muy selectivo por qué importa.',
    'Agregar una película nueva al índice sin reconstruirlo, y medir con un informe si los 100 candidatos le ganan a los 100 más populares de ML01.',
]))

# ---------------------------------------------------------------- la excusa
add('<h2 id="excusa">La excusa</h2>\n')
add(f'<p>En <a href="{ML3}">ML03</a>, la lista de una persona salía de multiplicar su vector por el de cada película del catálogo. Con 9 742 películas son 623 488 multiplicaciones, nada. Con los 100 millones de ítems de Mercado Barrio, el ejemplo de <a href="{M45}#problema">M45</a>, son 12 800 millones por request, y la <dfn data-term="generacion-candidatos">generación de candidatos</dfn> tiene unos 25 milisegundos. Esta guía arma la solución de M45 en chico: un modelo que pone a personas y películas en el mismo espacio, y un índice que encuentra las más cercanas sin mirarlas todas.</p>\n')
add(f'<p>El modelo es el de <dfn data-term="two-tower">dos torres</dfn>: una red convierte la historia de una persona en un vector, otra convierte una película (su id y sus géneros, y si quieres su título) en otro, y el puntaje es el producto entre los dos. Se entrena con <dfn data-term="in-batch-negatives">negativos dentro del lote</dfn> y la corrección por frecuencia de <a href="{M45}#entrenar-correccion">M45</a>. Los vectores de las películas van a tres índices de FAISS y a pgvector, y cada uno se mide contra la búsqueda exacta, que es la vara de un índice aproximado. La vara del modelo es otra: lo popular de <a href="{ML1}">ML01</a>, con el laboratorio de <a href="{ML0}">ML00</a> y el <dfn data-term="recall-at-k">recall@100</dfn>, porque esta etapa no ordena: junta candidatos.</p>\n')
add('<p>Al final, una API devuelve los 100 candidatos de una persona, con o sin el filtro de stock, y recibe películas nuevas que entran al índice en el momento, sin reconstruirlo. PostgreSQL corre en Docker; lo demás, en un proceso de Python.</p>\n')


def arch():
    f = 'fml041'
    b = []
    b.append('<rect class="dg-frame" x="8" y="8" width="756" height="496" rx="8"/>')
    b.append(text(20, 494, 'tu máquina', 'dg-group'))
    b.append(box(24, 48, 140, 46, 'tu terminal', 'uv run reco …', 'client', 'terminal'))
    b.append('<g data-part="fallas"><rect class="dg-warnbox" x="24" y="230" width="140" height="44" rx="6"/>'
             + text(94, 249, 'fallas.py', 'dg-label', 'middle') + text(94, 264, 'logq, viejo, filtro', 'dg-tiny', 'middle') + '</g>')
    b.append('<g data-part="tests"><rect class="dg-box" x="24" y="300" width="140" height="44" rx="6"/>'
             + text(94, 319, 'tests/', 'dg-label', 'middle') + text(94, 334, 'pytest, juguetes', 'dg-tiny', 'middle') + '</g>')
    b.append(box(24, 436, 140, 46, 'curl', 'HTTP :8000', 'client', 'curl'))
    b.append('<rect class="dg-frame" x="184" y="32" width="206" height="352" rx="8"/>')
    b.append(text(196, 48, 'proceso de Python (uv run reco)', 'dg-group'))
    items = [('cli', 'cli.py', 'comandos', 'service'), ('config', 'config.py', 'rutas y perillas', None),
             ('laboratorio', 'laboratorio', 'de ML00 y ML01', 'service'), ('catalogo', 'catalogo, ejemplos', 'ids y pares', 'service'),
             ('torres', 'torres.py', 'PyTorch', 'gpu'), ('texto', 'texto.py', 'opcional', 'external'),
             ('indices', 'indices.py', 'FAISS', 'cache'), ('recuperar', 'recuperar.py', 'candidatos', 'service'),
             ('informe', 'informe.py', 'mide todo', 'service'), ('pg', 'pg.py', 'pgvector', 'db')]
    for i, (part, lab, sub, layer) in enumerate(items):
        y = 58 + i * 32
        rect = (f'<rect class="dg-layer" x="196" y="{y}" width="186" height="26" rx="6" style="--c: var(--l-{layer})"/>' if layer
                else f'<rect class="dg-box" x="196" y="{y}" width="186" height="26" rx="6"/>')
        b.append(f'<g data-part="{part}">{rect}' + text(204, y + 17, lab, 'dg-small') + text(374, y + 17, sub, 'dg-tiny', 'end') + '</g>')
    b.append('<rect class="dg-frame" x="184" y="404" width="206" height="90" rx="8"/>')
    b.append(text(196, 420, 'otro proceso (reco servir)', 'dg-group'))
    b.append(box(196, 436, 186, 46, 'api.py', 'uvicorn en 127.0.0.1', 'service', 'api'))
    b.append('<rect class="dg-frame" x="410" y="32" width="180" height="252" rx="8"/>')
    b.append(text(422, 48, 'datos/', 'dg-group'))
    ds = [('crudo', 'crudo/', 'zip y CSV'), ('parquet', 'parquet/', 'ratings, películas'), ('particion', 'particion/', 'train y test'),
          ('dmodelos', 'modelos/', '.pt, .npz'), ('dindices', 'indices/', '.faiss'), ('dtexto', 'texto/', 'opcional'),
          ('dinforme', 'informe/', 'CSV')]
    for i, (part, lab, sub) in enumerate(ds):
        y = 58 + i * 32
        b.append(f'<g data-part="{part}"><rect class="dg-layer" x="422" y="{y}" width="156" height="26" rx="6" style="--c: var(--l-db)"/>'
                 + text(430, y + 17, lab, 'dg-small') + text(570, y + 17, sub, 'dg-tiny', 'end') + '</g>')
    b.append('<g data-part="memoria"><rect class="dg-box" x="422" y="436" width="156" height="46" rx="8"/>'
             + text(500, 455, 'en memoria de la API', 'dg-small', 'middle') + text(500, 471, 'índice, U, torre de ítems', 'dg-tiny', 'middle') + '</g>')
    b.append(box(616, 60, 140, 46, 'GroupLens', 'HTTPS, una vez', 'external', 'grouplens'))
    b.append(box(616, 180, 140, 46, 'Ollama, opcional', 'nomic-embed-text', 'external', 'ollama'))
    b.append(box(616, 302, 140, 46, 'PostgreSQL 18', 'pgvector, Docker', 'db', 'postgres'))
    b.append(edge(f, 'M164 71 H194'))
    b.append(edge(f, 'M382 130 H398 V20 H686 V58'))
    b.append(edge(f, 'M392 160 H408'))
    b.append(edge(f, 'M382 236 H404 V296 H596 V203 H614', dashed=True))
    b.append(edge(f, 'M382 359 H600 V325 H614'))
    b.append(edge(f, 'M164 459 H194'))
    b.append(edge(f, 'M382 459 H420'))
    b.append(edge(f, 'M164 252 H182'))
    b.append(edge(f, 'M164 322 H182'))
    for n, x, y in [(1, 178, 57), (2, 540, 20), (3, 400, 146), (4, 500, 296), (5, 500, 359), (6, 179, 445),
                    (7, 401, 445), (8, 173, 238), (9, 173, 308)]:
        b.append(pin(n, x, y))
    desc = ('Todo corre en tu máquina. A la izquierda, tu terminal, fallas.py, las pruebas y curl. En el centro, un proceso de Python, uv run reco, '
            'con cli, config, el laboratorio, catalogo y ejemplos, torres con PyTorch, texto (opcional), indices con FAISS, recuperar, informe y pg; '
            'debajo, otro proceso, reco servir, con api.py. A la derecha, la carpeta datos y la memoria de la API, con el índice, U y la torre de ítems. '
            'En la columna de afuera, GroupLens, Ollama (opcional) y PostgreSQL con pgvector en Docker. Nueve flechas numeradas: el comando, la descarga, '
            'los archivos que se escriben, los vectores de texto, las consultas SQL, curl que pide a la API, la API que carga su memoria, fallas.py y las pruebas.')
    return svg(f, 770, 512, 'Dos torres: qué corre dónde y qué viaja por cada flecha', desc, '\n'.join(b))


add(figure(arch(), '<b>Figura ML04.1.</b> Todo lo que vas a armar. Lo único que sale a Internet es la descarga del laboratorio, una vez; Ollama y PostgreSQL corren en tu máquina.', arch=True))
add('<p>Cada flecha numerada es una conversación entre dos piezas:</p>\n')
add(table(['#', 'De → a', 'Protocolo y formato', 'Ejemplo', 'Con qué permiso'], [
    ['1', 'terminal → <code>cli.py</code>', 'un proceso nuevo; los argumentos llegan como texto', '<code>uv run reco entrenar</code>', 'tu usuario del sistema'],
    ['2', 'el laboratorio → GroupLens', 'HTTPS al 443, <code>GET</code> de dos archivos', '<code>ml-latest-small.zip</code> y su <code>.md5</code>', 'ninguno: son públicos'],
    ['3', 'el proceso → <code>datos/</code>', 'archivos: Parquet, el modelo de PyTorch, vectores de numpy e índices de FAISS', '<code>modelos/por-usuario/torres.npz</code>, <code>indices/por-usuario/torres-hnsw.faiss</code>', 'tu usuario, dentro del proyecto'],
    ['4', '<code>texto.py</code> → Ollama', 'HTTP a <code>127.0.0.1:11434</code>, JSON; opcional', '<code>POST /api/embed</code> con 64 títulos', 'ninguno: Ollama escucha solo en tu máquina'],
    ['5', '<code>pg.py</code> → PostgreSQL', 'el protocolo de PostgreSQL al <code>127.0.0.1:55440</code>', '<code>SELECT movie_id FROM vectores ORDER BY v &lt;#&gt; $1 LIMIT 100</code>', 'el rol <code>reco</code>, dueño de la base del laboratorio'],
    ['6', 'curl → <code>api.py</code>', 'HTTP/1.1 en <code>127.0.0.1:8000</code>, JSON', '<code>GET /v1/usuarios/1/candidatos?k=10</code>', 'ninguno, y por eso escucha solo en <code>127.0.0.1</code>'],
    ['7', '<code>api.py</code> → su memoria', 'lee de <code>datos/</code> una vez, en la primera request', 'el índice HNSW, U y la torre de ítems', 'solo lectura sobre <code>datos/</code>; el índice en memoria sí cambia'],
    ['8', '<code>fallas.py</code> → el paquete', '<code>import</code>', '<code>recuperar.Espacio(vec, solo_conocidas=False)</code>', 'tu usuario'],
    ['9', '<code>tests/</code> → el paquete', '<code>import</code> en el mismo proceso', '<code>TestClient(api.app)</code> con vectores de juguete', 'ninguno: no leen <code>datos/</code> ni la base'],
]))
add('<p>La frontera es tu máquina. Hay dos puertos abiertos, y los dos escuchan solo en <code>127.0.0.1</code>: el 8000 de la API, que no pide credenciales, y el 55440 de PostgreSQL, con una contraseña de laboratorio. Lo único que cruza la frontera es la descarga, hacia adentro, una vez. Si usas Ollama para el texto, los títulos de las películas viajan a un proceso de tu máquina, no a Internet.</p>\n')

add('<h3 id="excusa-viaje">El viaje, por adelantado</h3>\n')
add('<p>Las dos mitades de la guía: la de arriba entrena e indexa, la de abajo sirve. La versión con cada salto está en <a href="#viaje">El viaje de un dato</a>.</p>\n')
add(figure(flow('fml04v0', 'Dos torres en ocho pasos',
                'Arriba: los positivos se convierten en pares de historia y película; las dos torres se entrenan con negativos dentro del lote; se guardan los vectores; '
                'se construyen los índices. Abajo: la API carga el índice, calcula nada para la persona porque su vector ya está guardado, busca los vecinos, saca lo visto y responde.',
                [('Pares', 'historia → película'), ('Entrenar', 'softmax sobre el lote'), ('Vectores', 'U y V en un .npz'), ('Indexar', 'exacto, HNSW, IVF-PQ'),
                 ('Cargar', 'índice y U en memoria'), ('Buscar', 'k + vistas vecinas'), ('Filtrar', 'stock, durante'), ('Cortar', 'sin lo visto, k')]),
              '<b>Figura ML04.2.</b> El entrenamiento y el servicio. Entre los dos viajan dos archivos: los vectores y el índice.'))

# ---------------------------------------------------------------- antes de empezar
add('<h2 id="antes">Antes de empezar</h2>\n')
add('<h3 id="ae-repaso">Lo que viene de ML00, ML01 y ML03</h3>\n')
add('<p>Seis ideas de las guías anteriores vuelven aquí. Si las hiciste, la figura te dice dónde reaparece cada una; si no, cada fila de la tabla lleva a la sección que la explica. El <a href="#paso-laboratorio">paso 1</a> trae el laboratorio completo, así que esta guía funciona sola.</p>\n')
add(figure(cards('fml04r', 'Lo que vuelve de ML00, ML01 y ML03', 'Seis tarjetas: la partición por tiempo, el recomendador como función, las métricas con intervalos, la línea base del conteo, un vector por persona y el arranque en frío, cada una con lo que se vio y cómo vuelve en esta guía.', [
    ('Partición por tiempo', 'El pasado de cada usuario entrena y su último 10 % examina (ML00).', 'Ahora también ordena los ejemplos: cada positivo se aprende solo con lo que vino antes.'),
    ('Recomendador como función', 'Recibe usuario, vistos y k, y devuelve una lista (ML00).', 'recuperar.recomendador devuelve una con esa firma, para cada índice.'),
    ('Métricas con intervalos', 'Recall y cobertura con el bootstrap y la diferencia pareada (ML01).', 'Con k = 100: esta etapa junta candidatos, no ordena los diez de arriba.'),
    ('La línea base', 'Contar positivos por película (ML01).', 'Sus 100 primeras son la vara del modelo, el relleno y la lista de quien no tiene vector.'),
    ('Un vector por persona', 'ALS aprendía U y V, y el puntaje era su producto (ML03).', 'Las torres también: la diferencia es que V sale de una red que lee la película.'),
    ('Películas sin fila', 'ALS no sabía nada de una película nueva (ML03).', 'La torre de ítems le da un vector con sus géneros: el problema pasa a ser el índice.'),
]), '<b>Figura ML04.R.</b> Lo que vuelve, y dónde.'))
add(table(['Idea', 'Dónde se explica', 'Dónde la usas aquí'], [
    ['La partición por tiempo', f'<a href="{ML0}#ae-particion">ML00, El pasado entrena y el futuro examina</a>', '<a href="#paso-catalogo">Paso 2</a>'],
    ['El recomendador como función', f'<a href="{ML0}#paso-evaluar">ML00, El evaluador</a>', '<a href="#paso-indices">Paso 5</a>'],
    ['Las métricas', f'<a href="{ML0}#ae-metricas">ML00, Recall@k, NDCG@k y cobertura</a>', '<a href="#paso-informe">Paso 7</a>'],
    ['Los intervalos', f'<a href="{ML1}#ae-bootstrap">ML01, El bootstrap</a> y <a href="{ML1}#ae-pareada">la diferencia pareada</a>', '<a href="#paso-informe">Paso 7</a>'],
    ['La línea base', f'<a href="{ML1}#ae-popular">ML01, Cuatro maneras de contar lo popular</a>', '<a href="#paso-informe">Paso 7</a>'],
    ['Un vector por persona', f'<a href="{ML3}#ae-factores">ML03, Un vector por persona y otro por película</a>', '<a href="#ae-torres">Las dos torres</a>'],
    ['El arranque en frío', f'<a href="{ML3}#comprueba-fallas">ML03, la falla 3</a> y <a href="{M44}#frio">M44</a>', '<a href="#ae-frescura">Un índice que cambia</a>'],
]))

add('<h3 id="ae-instalar">Qué tienes que tener instalado</h3>\n')
add(table(['Herramienta', 'Para qué', 'Cómo comprobarlo'], [
    ['Git Bash, solo en Windows', 'Los comandos de la guía son de bash.', '<code>bash --version</code>'],
    ['uv', 'Instala Python 3.13 y las dependencias, PyTorch incluido.', '<code>uv --version</code>'],
    ['Docker con Compose', 'PostgreSQL con pgvector, en el paso 6.', '<code>docker compose version</code>'],
    ['curl', 'Pedirle candidatos a la API desde la terminal.', '<code>curl --version</code>'],
    ['Ollama, opcional', 'Los vectores de texto del paso 4. Sin él, la guía funciona igual.', '<code>ollama list</code> muestra <code>nomic-embed-text</code>'],
]))
add(f'<p>Cómo se instalan la terminal y uv está en <a href="{ML0}#ae-terminal">Antes de empezar de ML00</a>; Docker, en <a href="{ML1}#ae-docker">ML01</a>; Ollama y el modelo de embeddings, en <a href="{IA5}#ae-embeddings">IA05</a>. Crea la carpeta del proyecto y entra:</p>\n')
add(code('bash', 'mkdir ml04-dos-torres\ncd ml04-dos-torres'))
add(callout('def', 'PyTorch sin GPU', '<p>PyTorch publica dos tipos de paquetes: con CUDA, de varios gigabytes, y solo para CPU, mucho más chicos. Esta guía entrena una red pequeña y no necesita GPU, así que el <code>pyproject.toml</code> le dice a uv que en Linux y Windows baje PyTorch del índice de paquetes para CPU de PyTorch, como recomienda la guía de uv <span class="badge badge--doc">Documentado</span>. En macOS, el paquete de PyPI ya es el de CPU. FAISS se instala desde PyPI como <code>faiss-cpu</code>, con ruedas para Python 3.13 en las tres plataformas de 64 bits.</p>'))

add('<h3 id="ae-lamina">Los términos de la guía</h3>\n')
add(figure(plate('fml04l', 'Lámina ML04.A: los términos de la recuperación',
                 'Doce términos en una rejilla: torre de usuario, torre de ítem, embedding, negativos del lote, temperatura, corrección por frecuencia, búsqueda exacta, HNSW, IVF-PQ, recall contra la exacta, filtrar durante e índice viejo.',
                 [('Torre de usuario', 'historia → u'), ('Torre de ítem', 'id + géneros → v'), ('Embedding', 'id → 64 números'),
                  ('Negativos del lote', 'los ítems de los demás'), ('Temperatura', 'u · v / 0.05'), ('Corrección por frecuencia', '− ln q'),
                  ('Búsqueda exacta', 'u · v con todas'), ('HNSW', 'grafo por pisos'), ('IVF-PQ', 'celdas y códigos'),
                  ('Recall contra la exacta', '|aprox ∩ exacta| / k'), ('Filtrar durante', 'IDSelector, iterative_scan'), ('Índice viejo', 'lo nuevo no aparece')], 'cache'),
              '<b>Lámina ML04.A.</b> Los doce términos, cada uno con su fórmula o su ejemplo. La clave de abajo dice dónde se explica cada uno.'))
add(plate_key([
    ('Torre de usuario', 'La red que convierte las últimas películas que le gustaron a alguien en un vector de 64 números.', 'ae-torres', 'Las dos torres'),
    ('Torre de ítem', 'La red que convierte una película (su id, sus géneros y, si quieres, su título) en un vector del mismo espacio.', 'ae-torres', 'Las dos torres'),
    ('Embedding', 'Una tabla con un vector aprendido por id. PyTorch la llama <code>nn.Embedding</code>.', 'ae-pytorch', 'PyTorch en cuatro piezas'),
    ('Negativos del lote', 'Para cada persona del lote, las películas de las otras hacen de negativas: no hay que buscar negativos aparte.', 'ae-lote', 'Aprender con el lote'),
    ('Temperatura', 'Un número que divide los productos antes del softmax: cuanto más chico, más se castiga a las negativas cercanas.', 'ae-lote', 'Aprender con el lote'),
    ('Corrección por frecuencia', 'Restarle a cada columna el logaritmo de cuán seguido aparece la película en los lotes, para no castigar de más a las populares.', 'ae-lote', 'Aprender con el lote'),
    ('Búsqueda exacta', 'Comparar el vector de la persona con todas las películas. Es lenta y es la vara de los índices.', 'ae-ann', 'Tres índices'),
    ('HNSW', 'Un grafo de vecinos en varios pisos que se recorre de forma golosa.', 'ae-ann', 'Tres índices'),
    ('IVF-PQ', 'Celdas de k-means donde mirar, y vectores comprimidos a unos pocos bytes.', 'ae-ann', 'Tres índices'),
    ('Recall contra la exacta', 'De los k vecinos que da la búsqueda exacta, qué fracción encontró el índice.', 'ae-ann', 'Tres índices'),
    ('Filtrar durante', 'Que el índice solo pueda devolver lo que pasa el filtro, en lugar de filtrar lo que devolvió.', 'ae-filtros', 'Filtrar sin perder candidatos'),
    ('Índice viejo', 'Un índice construido antes de que llegaran películas nuevas: no las puede devolver aunque el modelo sí las conozca.', 'ae-frescura', 'Un índice que cambia'),
]))

# ---------- las dos torres
add('<h3 id="ae-torres">Las dos torres</h3>\n')
add(analogy('Dos traductores que no se conocen y escriben en el mismo idioma. Uno lee el diario de una persona (las películas que le gustaron) y escribe su gusto en 64 números. El otro lee la ficha de una película y escribe de qué trata, también en 64 números. Como los dos escriben en el mismo idioma, comparar es multiplicar: si los números se parecen, a esa persona le va a gustar esa película. Y como el segundo traductor no necesita a la persona, todas las fichas se traducen antes, de noche.'))
add(f'<p>En ML03, el vector de una persona y el de una película eran filas de dos tablas aprendidas con ALS. Aquí cada uno sale de una red. La <b>torre de usuario</b> toma los números de las últimas 50 películas que le gustaron, busca el vector de cada una en una tabla, los promedia y los pasa por dos capas. La <b>torre de ítem</b> suma el vector del id de la película, uno que sale de sus géneros y, si lo activas, uno que sale de su título, y también pasa por dos capas. Las dos terminan normalizando, así que el producto entre los dos vectores es el coseno: un número entre −1 y 1. La teoría está en <a href="{M45}#two-tower">M45</a>.</p>\n')


def torres_fig():
    f = 'fml04t'
    b = []
    b.append(text(24, 28, 'torre de usuario', 'dg-group'))
    b.append(box(24, 40, 330, 40, 'historia: las últimas 50 positivas', '[0, 0, …, 812, 77, 1203]', 'client'))
    b.append(box(24, 104, 330, 40, 'nn.Embedding(n + 1, 64)', '50 × 64, ceros en el relleno', 'gpu'))
    b.append(box(24, 168, 330, 40, 'promedio de las no vacías', '64 números', 'gpu'))
    b.append(box(24, 232, 330, 40, 'Linear, ReLU, Linear', '64 → 64 → 64', 'gpu'))
    b.append(box(24, 296, 330, 40, 'normalizar', 'u, de largo 1', 'service'))
    b.append(text(416, 28, 'torre de ítem', 'dg-group'))
    b.append(box(416, 40, 100, 40, 'id', 'nn.Embedding', 'gpu'))
    b.append(box(530, 40, 100, 40, 'géneros', 'Linear(20, 64)', 'gpu'))
    b.append(box(644, 40, 106, 40, 'título', 'opcional', 'external'))
    b.append(box(416, 168, 334, 40, 'suma', '64 números', 'gpu'))
    b.append(box(416, 232, 334, 40, 'Linear, ReLU, Linear', '64 → 64 → 64', 'gpu'))
    b.append(box(416, 296, 334, 40, 'normalizar', 'v, de largo 1', 'service'))
    for x1, y1, y2 in [(189, 80, 102), (189, 144, 166), (189, 208, 230), (189, 272, 294), (583, 208, 230), (583, 272, 294)]:
        b.append(edge(f, f'M{x1} {y1} V{y2}'))
    b.append(edge(f, 'M466 80 V166'))
    b.append(edge(f, 'M580 80 V166'))
    b.append(edge(f, 'M697 80 V166', dashed=True))
    b.append(box(255, 366, 260, 44, 'puntaje = u · v', 'el coseno, entre −1 y 1', 'service', cls='dg-box--em'))
    b.append(edge(f, 'M189 336 V388 H253'))
    b.append(edge(f, 'M583 336 V388 H517'))
    return svg(f, 770, 424, 'Las dos torres', 'A la izquierda, la torre de usuario: la historia de 50 números pasa por una tabla de embeddings, se promedia, pasa por dos capas y se normaliza. '
               'A la derecha, la torre de ítem: el embedding del id, una capa lineal de los géneros y, opcional, una del título se suman, pasan por dos capas y se normalizan. '
               'Abajo, el puntaje: el producto entre los dos vectores, que es el coseno.', '\n'.join(b))


add(figure(torres_fig(), '<b>Figura ML04.3.</b> Las dos torres. Lo único que comparten es el espacio de llegada: la torre de ítem nunca ve a la persona, y por eso todas las películas se pueden vectorizar antes y guardar en un índice.'))
add(figure(ficha('fml04f1', 'la torre de ítem', 'El id de la película (0 si es nueva), sus géneros y, si quieres, su título.',
                 'Suma tres vectores aprendidos, los pasa por dos capas y normaliza.', 'Un vector de 64 números de largo 1.',
                 ['id 0, ["Drama"]', '→ [0.11, −0.07, …]'], 'Una película nueva no tendría vector hasta el próximo entrenamiento, como en ML03.',
                 '<code>reco/torres.py</code>, paso 3'),
              '<b>Figura ML04.4.</b> La ficha de la torre de ítem. El 0 es la clave: una película que el modelo no vio entrar igual tiene géneros.'))

# ---------- pytorch
add('<h3 id="ae-pytorch">PyTorch en cuatro piezas</h3>\n')
add(analogy('Una receta que se corrige sola. La cocinas (calcular), la pruebas y anotas qué tan lejos quedó del sabor buscado (la pérdida), averiguas cuánto culpa tiene cada ingrediente (el gradiente) y ajustas un poco cada cantidad (el paso). Repites con otra tanda de comensales.'))
add('<p>No hace falta saber PyTorch para seguir la guía, pero sí reconocer cuatro piezas, porque aparecen en todos los bloques de <code>torres.py</code>:</p>\n')
add(table(['Pieza', 'Qué es', 'Dónde la ves'], [
    ['<code>torch.Tensor</code>', 'Un arreglo de números como el de numpy, que además recuerda cómo se calculó.', '<code>torch.from_numpy(hist)</code>'],
    ['<code>nn.Module</code>', 'Una clase con parámetros aprendibles y un cálculo. Las capas (<code>nn.Linear</code>, <code>nn.Embedding</code>) son módulos, y las torres son un módulo hecho de módulos.', '<code>class Torres(nn.Module)</code>'],
    ['<code>loss.backward()</code>', 'Recorre el cálculo al revés y deja en cada parámetro cuánto subiría la pérdida si lo subieras: el gradiente.', 'una vez por lote'],
    ['<code>opt.step()</code>', 'Mueve cada parámetro un poco en contra de su gradiente. Adam ajusta cuánto según la historia de cada uno.', '<code>torch.optim.Adam(..., lr=0.003)</code>'],
]))
add(figure(flow('fml04p', 'Un paso de entrenamiento',
                'Cuatro cajas en ciclo: un lote de 512 pares entra a las dos torres, sale una matriz de 512 por 512 productos, la pérdida la resume en un número, backward calcula los gradientes y step mueve los parámetros. Después, otro lote.',
                [('Lote', '512 historias y 512 películas'), ('Torres', 'u y v: 512 × 64 cada uno'), ('Pérdida', 'softmax sobre 512 columnas'),
                 ('backward, step', 'gradientes y un paso de Adam')], 'gpu'),
              '<b>Figura ML04.5.</b> Un paso. Una época son unos cien pasos con MovieLens small; el entrenamiento son diez épocas.'))
add(pydef('<code>@torch.no_grad()</code> encima de una función le dice a PyTorch que no recuerde el cálculo, porque no va a haber <code>backward</code>: así se calculan los vectores que se guardan, con menos memoria. <code>modelo.eval()</code> es otra cosa: avisa a las capas que se comporten como al servir; estas torres no tienen capas que cambien, pero la costumbre evita sorpresas. Lo demás de Python que usa la guía está en <a href="ia00-laboratorio.html#ae-python">IA00</a>.'))

# ---------- el lote
add('<h3 id="ae-lote">Aprender con el lote</h3>\n')
add(analogy('Una fiesta con tarjetas de nombre. A cada invitado le das su tarjeta y las de los demás mezcladas, y le pides que encuentre la suya. Si la encuentra rápido, se conoce bien. Las tarjetas de los otros invitados son las negativas, y no tuviste que imprimir tarjetas falsas: ya estaban en la fiesta.'))
add(f'<p>Un lote tiene 512 pares (historia, película). Las dos torres dan 512 vectores de personas y 512 de películas, y la matriz de productos entre todos mide 512 × 512. Para la fila de una persona, la columna de su película es la positiva y las otras 511 son negativas, sin costo extra: es el truco de <a href="{M45}#entrenar-torres">M45</a>. La pérdida es el softmax de cada fila con la diagonal como respuesta correcta.</p>\n')


def lote_fig():
    f = 'fml04b'
    b = []
    names = ['Ana', 'Beto', 'Ceci']
    movies = ['Toy Story', 'Alien', 'Amélie']
    vals = [['0.10', '0.025', '−0.05'], ['0.02', '0.12', '0.00'], ['0.04', '0.01', '0.09']]
    b.append(text(160, 30, 'u · v (cosenos)', 'dg-group'))
    for j, m in enumerate(movies):
        b.append(text(190 + j * 96, 52, m, 'dg-small', 'middle'))
    for i, n in enumerate(names):
        y = 62 + i * 44
        b.append(text(130, y + 26, n, 'dg-small', 'end'))
        for j in range(3):
            cls = 'dg-ok' if i == j else 'dg-box'
            b.append(f'<rect class="{cls}" x="{146 + j * 96}" y="{y}" width="88" height="36" rx="6"/>')
            b.append(text(190 + j * 96, y + 23, vals[i][j], 'dg-small dg-mono', 'middle'))
    b.append(text(470, 30, 'la fila de Ana, dividida por 0.05', 'dg-group'))
    for j, (v, p) in enumerate([('2.0', '0.786'), ('0.5', '0.175'), ('−1.0', '0.039')]):
        x = 470 + j * 96
        b.append(f'<rect class="{"dg-ok" if j == 0 else "dg-box"}" x="{x}" y="62" width="88" height="36" rx="6"/>')
        b.append(text(x + 44, 85, v, 'dg-small dg-mono', 'middle'))
        b.append(f'<rect class="dg-box" x="{x}" y="128" width="88" height="36" rx="6"/>')
        b.append(text(x + 44, 151, p, 'dg-small dg-mono', 'middle'))
    b.append(edge(f, 'M434 80 H466'))
    b.append(text(470, 120, 'softmax', 'dg-tiny'))
    b.append(text(470, 196, 'pérdida de la fila: −ln 0.786 = 0.241', 'dg-small'))
    b.append(text(470, 218, 'la diagonal (verde) es la respuesta correcta', 'dg-tiny'))
    return svg(f, 770, 240, 'Negativos dentro del lote', 'A la izquierda, una matriz de tres personas por tres películas con los cosenos; la diagonal es la película de cada persona. '
               'A la derecha, la fila de Ana dividida por la temperatura 0.05: 2.0, 0.5 y −1.0; el softmax da 0.786, 0.175 y 0.039, y la pérdida de la fila es 0.241.', '\n'.join(b))


add(figure(lote_fig(), '<b>Figura ML04.6.</b> Tres personas de un lote. Son los números de la <a href="../modules/m45-recuperacion.html#entrenar-torres">figura 45.5</a>, escritos como cosenos: divididos por la temperatura 0.05 dan los mismos 2.0, 0.5 y −1.0.'))
add(callout('def', 'Matemática de por medio: la temperatura', '<p>Los cosenos viven entre −1 y 1, y un softmax sobre números tan juntos reparte casi lo mismo entre todas las columnas: no distingue. Dividir por una temperatura chica estira la escala. Con 0.05, un coseno de 0.10 vale 2.0 y uno de −0.05 vale −1.0, y el softmax ya separa. Bajarla demasiado hace que una sola negativa parecida domine la pérdida de la fila; por eso es una perilla, en <code>config.TORRES</code>.</p>'))
add(f'<p>Dos detalles más, los dos en la función <code>perdida</code>. El primero es la <b>corrección por frecuencia</b>: una película popular aparece en muchos lotes y hace de negativa de casi todos, y el modelo aprende a hundirla. Se compensa restando de cada columna el logaritmo de la probabilidad de esa película en los lotes, que aquí se estima contando cuántas veces es el positivo de un ejemplo. El segundo son las <b>colisiones</b>: si dos personas del lote eligieron la misma película, esa columna es la positiva de las dos, y no puede ser la negativa de ninguna. Se tapa con −∞ antes del softmax.</p>\n')
add(figure(compare('fml04g', 'La corrección por frecuencia, con el juguete de las pruebas',
                   'A la izquierda, sin corrección: las dos filas con logits 1 y 0 y una pérdida media de 0.3133. A la derecha, con q de 0.5 y 0.25: la columna popular sube 0.693 y la rara 1.386, las pérdidas de las filas son 0.5514 y 0.1688, y la media es 0.3601.',
                   ['logits: [[1, 0], [0, 1]]', 'fila 0: ln(1 + e⁻¹) = 0.3133', 'fila 1: ln(1 + e⁻¹) = 0.3133', 'media: 0.3133', '', 'las dos películas pesan igual como negativas'],
                   ['q = [0.5, 0.25]: − ln q = [+0.693, +1.386]', 'fila 0: [1.693, 1.386] → 0.5514', 'fila 1: [0.693, 2.386] → 0.1688', 'media: 0.3601',
                    '', 'la rara sube más: la popular castiga menos'], 'Sin corrección', 'Con − ln q', bad_left=False),
              '<b>Figura ML04.7.</b> La cuenta de <code>test_perdida_con_log_q_a_mano</code>. La fila de la película popular pierde más con la corrección, porque su competidora rara subió más que ella: el gradiente deja de empujar a la popular hacia abajo.'))
add(callout('def', 'Matemática de por medio: la cuenta de la fila 0', '<p>Con la corrección, la fila 0 tiene 1 + 0.693 = 1.693 en su columna y 0 + 1.386 = 1.386 en la otra. El softmax de la positiva es e^1.693 / (e^1.693 + e^1.386) = 1 / (1 + e^(1.386 − 1.693)) = 1 / (1 + e^−0.307) = 1 / 1.736 = 0.576, y la pérdida es −ln 0.576 = 0.5514. Para la fila 1, 1 / (1 + e^(0.693 − 2.386)) = 1 / 1.184 = 0.845, y −ln 0.845 = 0.1688.</p>'))

# ---------- tres índices
add('<h3 id="ae-ann">Tres índices: exacto, HNSW e IVF-PQ</h3>\n')
add(analogy('Buscar al vecino más parecido en una ciudad. La búsqueda exacta toca todas las puertas. HNSW pregunta en una red de conocidos: salta de amigo en amigo hacia quien se parece más, primero entre gente de todo el país y después en el barrio. IVF-PQ va al código postal correcto y a los dos de al lado, y en lugar de mirar a cada vecino lee una ficha resumida.'))
add(f'<p>Un índice de <dfn data-term="ann">vecinos aproximados</dfn> cambia exactitud por velocidad, y lo único que importa medir es cuánta exactitud se pierde. La vara no es la prueba ni la línea base: es la búsqueda exacta con los mismos vectores. Si de los 100 vecinos exactos el índice encontró 97, su recall contra la exacta es 0.97, y el modelo con ese índice se comporta casi como el modelo sin índice. La teoría de cada uno está en M45: <a href="{M45}#hnsw">HNSW</a>, <a href="{M45}#ivf">IVF</a> y <a href="{M45}#pq">PQ</a>.</p>\n')
add(table(['Índice', 'Clase de FAISS', 'Qué mira en una búsqueda', 'Perillas de esta guía', 'Qué pierde'], [
    ['Exacto', '<code>IndexFlatIP</code>', 'Todos los vectores, con producto interno.', 'Ninguna.', 'Nada: es la vara.'],
    ['<dfn data-term="hnsw">HNSW</dfn>', '<code>IndexHNSWFlat</code>', 'Los nodos que visita el recorrido goloso, piso por piso.', '<code>m = 32</code> vecinos por nodo, <code>efConstruction = 200</code>, <code>efSearch = 128</code>.', 'Algún vecino que el recorrido no alcanzó. Más memoria que el exacto: el grafo.'],
    ['<dfn data-term="ivf">IVF</dfn> con <dfn data-term="pq">PQ</dfn>', '<code>IndexIVFPQ</code>', 'Las celdas de los 8 centroides más cercanos, con distancias aproximadas.', '<code>nlist = 64</code> celdas, <code>nprobe = 8</code>, 16 subvectores de 8 bits.', 'Vecinos en celdas que no miró, y orden por distancias comprimidas.'],
]))
add(f'<p>Con 64 dimensiones, un vector en float32 ocupa 256 bytes. IVF-PQ lo guarda en 16 bytes: 16 subvectores de 4 dimensiones, cada uno reemplazado por el número de uno de sus 256 centroides. Con 9 000 películas todo entra en memoria y la compresión no hace falta; se mide igual, porque con los 100 millones de M45 es lo que decide si el índice entra en una máquina.</p>\n')
add(callout('fail', 'Por qué los vectores van normalizados', '<p>FAISS busca por producto interno (<code>METRIC_INNER_PRODUCT</code>) y pgvector ordena por <code>&lt;#&gt;</code>, el producto interno con el signo cambiado. Las torres normalizan sus salidas, así que el producto interno es el coseno y las dos librerías ordenan igual que el entrenamiento. Si quitaras la normalización, el índice seguiría ordenando por producto interno, y una película con un vector largo saldría arriba para todo el mundo.</p>'))

# ---------- filtros
add('<h3 id="ae-filtros">Filtrar sin perder candidatos</h3>\n')
add(analogy('Pedir las diez casas más cercanas que estén en venta. Si pides las diez más cercanas y después tachas las que no se venden, te quedan dos. Si le dices a la inmobiliaria desde el principio que solo te muestre las que se venden, vuelve con diez.'))
add(f'<p>Esta guía inventa un stock: cada película está disponible con probabilidad 0.9, con una semilla fija para que la misma película quede igual en cada corrida. Pedir solo lo que tiene stock se puede hacer de dos formas, y la diferencia es la de <a href="{M45}#filtros">M45</a>: <b>filtrar después</b> pide 100 vecinos y descarta los que no tienen stock, y devuelve menos de 100; <b>filtrar durante</b> le pasa al índice la lista de posiciones permitidas, y el índice solo devuelve esas. En FAISS es un <code>IDSelectorBatch</code> dentro de los parámetros de búsqueda {DOC}. En pgvector, el <code>WHERE</code> se aplica sobre lo que devuelve el HNSW, y desde la versión 0.8 <code>hnsw.iterative_scan</code> sigue buscando hasta juntar el <code>LIMIT</code> {DOC}.</p>\n')
add(figure(compare('fml04x', 'Filtrar después contra filtrar durante, con un 2 % de stock',
                   'A la izquierda, filtrar después: se piden 100 vecinos, pasan el filtro unos 2 y la lista queda corta. A la derecha, filtrar durante: el índice solo puede devolver las 180 permitidas y devuelve 100, aunque el recorrido de HNSW visita nodos que no puede devolver.',
                   ['pide 100 vecinos', 'tacha los que no tienen stock', 'con un 2 %: quedan unos 2', 'rellena con lo popular, o responde corto',
                    '', 'barato, y bien con un 90 % de stock'],
                   ['el índice solo puede devolver permitidas', 'con un 2 %: unas 180 de 9 000', 'devuelve 100, si las encuentra', 'el recorrido pasa por nodos prohibidos',
                    '', 'más trabajo por consulta'], 'Filtrar después', 'Filtrar durante'),
              '<b>Figura ML04.8.</b> La falla 3, por adelantado. Con el 90&#8239;% de stock las dos formas casi coinciden; con un 2&#8239;%, la primera deja la lista vacía. Las cifras de la derecha son la cuenta 0.02 × 9 000, no una medición.'))

# ---------- frescura
add('<h3 id="ae-frescura">Un índice que cambia</h3>\n')
add(analogy('Una guía telefónica impresa una vez al año. Quien se mudó en marzo existe, tiene teléfono, y no está en la guía hasta la próxima edición. La torre de ítem es la compañía telefónica: le da número a cualquiera. El índice es la guía: solo trae lo que había cuando se imprimió.'))
add(f'<p>En ML03, una película nueva no tenía fila en V y ningún modelo podía recomendarla. Aquí la torre de ítem le da un vector aunque el modelo no haya visto su id, porque usa sus géneros: el arranque en frío del ítem queda resuelto a medias. El problema se muda al índice. Si se construyó con las películas del entrenamiento, una película nueva no está, y no sale nunca, por buena que sea. M45 lo resuelve con un índice principal que se reconstruye de noche y un delta que recibe lo nuevo (<a href="{M45}#frescura-indice">un índice que cambia</a>). Esta guía hace las dos cosas: la falla 2 compara un índice viejo con uno rehecho, y la API mete en el índice, en el momento, la película que le mandas por <code>POST</code>.</p>\n')
add(figure(flow('fml04i', 'Una película nueva, del POST al primer candidato',
                'Cuatro cajas: llega POST /v1/peliculas con título y géneros; la torre de ítem calcula su vector con el id 0; el índice en memoria la agrega al final, con el candado tomado; la próxima consulta ya puede devolverla.',
                [('POST', '/v1/peliculas, Drama'), ('Torre de ítem', 'id 0 + géneros → v'), ('index.add(v)', 'con el candado'), ('Próxima consulta', 'ya puede salir')], 'cache'),
              '<b>Figura ML04.9.</b> El delta más simple posible: agregar al mismo índice. Vive en memoria y se pierde al reiniciar la API; en producción va a un índice aparte y persistente.'))

# ---------- pgvector
add('<h3 id="ae-pgvector">El mismo índice dentro de PostgreSQL</h3>\n')
add(f'<p>FAISS es una librería: el índice vive en la memoria de tu proceso, y filtrar por stock exige pasarle la lista de permitidas. pgvector es una extensión de PostgreSQL: el vector es una columna, el índice HNSW se crea con <code>CREATE INDEX</code> y el filtro es un <code>WHERE</code>. Ya lo usaste en <a href="{IA5}#ae-hnsw">IA05</a> con <code>vector_cosine_ops</code>; aquí va con <code>vector_ip_ops</code>, el producto interno, porque los vectores vienen normalizados. Tres cosas que hay que saber {DOC}:</p>\n')
add('<ul>\n<li><code>&lt;#&gt;</code> devuelve el producto interno <b>con el signo cambiado</b>, para que <code>ORDER BY</code> de menor a mayor ponga primero al más parecido.</li>\n'
    '<li>El HNSW de pgvector devuelve como mucho <code>hnsw.ef_search</code> filas, 40 por defecto. Con <code>LIMIT 100</code> y el valor por defecto, recibes 40.</li>\n'
    '<li>El filtro del <code>WHERE</code> se aplica sobre esas filas. Con un filtro selectivo, quedan pocas, salvo que actives <code>hnsw.iterative_scan</code>, que sigue recorriendo el grafo.</li>\n</ul>\n')
add(contra('pgvector no compite con FAISS en milisegundos: cada consulta cruza un socket y pasa por el planificador de PostgreSQL. Compite en lo demás: el stock, el precio y el vendedor viven en la misma base, se filtran con SQL, se respaldan y se replican como cualquier tabla. Con un catálogo que cabe en una máquina, eso suele pesar más que unos milisegundos.'))
