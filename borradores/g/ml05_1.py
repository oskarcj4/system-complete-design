# ML05, parte 1: objetivos, la excusa con la arquitectura, el viaje corto y Antes de empezar.

add(objectives([
    'Armar en DuckDB las features de cada par de persona y película con un join point-in-time, y comprobar con datos de juguete que nada posterior al instante de la consulta se cuela.',
    'Entrenar dos rankers con LightGBM sobre las mismas filas, uno binario y uno LambdaMART, y saber qué aprende cada uno.',
    'Calibrar las probabilidades del binario con regresión isotónica y medir la calibración con log loss y ECE.',
    'Comparar los dos con NDCG@10 contra el conteo de ML01, con intervalos pareados por usuario.',
    'Servir el ranker por HTTP con la misma definición de features del entrenamiento, y provocar tres fallas que no dan ningún error: una fuga del futuro, un skew de zona horaria y grupos desordenados.',
]))

# ---------------------------------------------------------------- la excusa
add('<h2 id="excusa">La excusa</h2>\n')
add(f'<p>En <a href="{ML4}">ML04</a> la etapa de recuperación entregaba 100 películas sin preocuparse por el orden. La página muestra diez, y casi nadie baja más. El <dfn data-term="ranker">ranker</dfn> es la etapa que ordena esos candidatos mirando mucho más que un producto de vectores: cuán popular es la película, cuánto hace que la persona no califica nada, qué géneros le gustan. Es la etapa de <a href="{M46}#que-predice">M46</a>, en chico y sobre MovieLens.</p>\n')
add(f'<p>El peligro está en las features. Si una se calcula con datos que todavía no existían en el momento de recomendar, la métrica offline sube y el modelo empeora en producción, sin un solo error en los logs. Es la <dfn data-term="data-leakage">fuga de datos</dfn> de <a href="{M43}#fugas">M43</a>, y por eso esta guía calcula cada fila con un <dfn data-term="point-in-time-join">join point-in-time</dfn>: cada consulta tiene un instante t y solo puede ver lo que pasó antes. La vara sigue siendo lo popular de <a href="{ML1}">ML01</a>, con el laboratorio de <a href="{ML0}">ML00</a>.</p>\n')
add(f'<p>Los candidatos de esta guía son las 200 películas con más positivos hasta t que la persona no vio {REF}. Se podrían usar los de ML02, ML03 o ML04, pero un generador de una sola consulta SQL deja ver lo que importa aquí, que es ordenar y no mentirse. El costo de esa elección está en <a href="#limitaciones">Limitaciones</a>. No hay Docker ni base de datos: todo es un proceso de Python y archivos.</p>\n')


def arch():
    f = 'fml051'
    b = []
    b.append('<rect class="dg-frame" x="8" y="8" width="756" height="452" rx="8"/>')
    b.append(text(20, 450, 'tu máquina', 'dg-group'))
    b.append(box(24, 52, 140, 46, 'tu terminal', 'uv run reco …', 'client', 'terminal'))
    b.append('<g data-part="fallas"><rect class="dg-warnbox" x="24" y="196" width="140" height="44" rx="6"/>'
             + text(94, 215, 'fallas.py', 'dg-label', 'middle') + text(94, 230, 'fuga, skew, grupos', 'dg-tiny', 'middle') + '</g>')
    b.append('<g data-part="tests"><rect class="dg-box" x="24" y="270" width="140" height="44" rx="6"/>'
             + text(94, 289, 'tests/', 'dg-label', 'middle') + text(94, 304, 'pytest, juguetes', 'dg-tiny', 'middle') + '</g>')
    b.append(box(24, 388, 140, 46, 'curl', 'HTTP :8000', 'client', 'curl'))
    b.append('<rect class="dg-frame" x="200" y="32" width="220" height="308" rx="8"/>')
    b.append(text(212, 48, 'proceso de Python (uv run reco)', 'dg-group'))
    items = [('cli', 'cli.py', 'comandos', 'service'), ('config', 'config.py', 'constantes', None),
             ('laboratorio', 'laboratorio', 'de ML00 y ML01', 'service'), ('consultas', 'consultas.py', 'quién y cuándo', 'service'),
             ('features', 'features.py', 'SQL en DuckDB', 'db'), ('lote', 'lote.py', 'filas e y', 'service'),
             ('ranker', 'ranker.py', 'LightGBM', 'gpu'), ('calibrar', 'calibrar.py', 'isotónica', 'gpu'),
             ('informe', 'informe.py', 'mide', 'service')]
    for i, (part, lab, sub, layer) in enumerate(items):
        y = 58 + i * 31
        rect = (f'<rect class="dg-layer" x="212" y="{y}" width="196" height="26" rx="6" style="--c: var(--l-{layer})"/>' if layer
                else f'<rect class="dg-box" x="212" y="{y}" width="196" height="26" rx="6"/>')
        b.append(f'<g data-part="{part}">{rect}' + text(220, y + 17, lab, 'dg-small') + text(400, y + 17, sub, 'dg-tiny', 'end') + '</g>')
    b.append('<rect class="dg-frame" x="200" y="358" width="220" height="90" rx="8"/>')
    b.append(text(212, 374, 'otro proceso (reco servir)', 'dg-group'))
    b.append(box(212, 388, 196, 46, 'api.py', 'uvicorn en 127.0.0.1', 'service', 'api'))
    b.append('<rect class="dg-frame" x="460" y="32" width="160" height="220" rx="8"/>')
    b.append(text(472, 48, 'datos/', 'dg-group'))
    ds = [('crudo', 'crudo/', 'zip, CSV'), ('parquet', 'parquet/', 'tablas'), ('particion', 'particion/', 'train, test'),
          ('dfeatures', 'features/', 'filas'), ('dmodelos', 'modelos/', '.txt, .json'), ('dinforme', 'informe/', 'CSV')]
    for i, (part, lab, sub) in enumerate(ds):
        y = 58 + i * 31
        b.append(f'<g data-part="{part}"><rect class="dg-layer" x="472" y="{y}" width="136" height="26" rx="6" style="--c: var(--l-db)"/>'
                 + text(480, y + 17, lab, 'dg-small') + text(600, y + 17, sub, 'dg-tiny', 'end') + '</g>')
    b.append('<g data-part="memoria"><rect class="dg-box" x="460" y="388" width="160" height="46" rx="8"/>'
             + text(540, 407, 'memoria de la API', 'dg-small', 'middle') + text(540, 423, 'eventos y booster', 'dg-tiny', 'middle') + '</g>')
    b.append(box(648, 60, 108, 46, 'GroupLens', 'HTTPS', 'external', 'grouplens'))
    b.append(edge(f, 'M164 75 H198'))
    b.append(edge(f, 'M408 132 H434 V20 H702 V58'))
    b.append(edge(f, 'M420 170 H458'))
    b.append(edge(f, 'M164 411 H210'))
    b.append(edge(f, 'M408 411 H458'))
    b.append(edge(f, 'M164 218 H198'))
    b.append(edge(f, 'M164 292 H198'))
    for n, x, y in [(1, 182, 61), (2, 560, 20), (3, 440, 158), (4, 180, 397), (5, 434, 397), (6, 182, 204), (7, 182, 278)]:
        b.append(pin(n, x, y))
    desc = ('Todo corre en tu máquina. A la izquierda, tu terminal, fallas.py, las pruebas y curl. En el centro, un proceso de Python, uv run reco, con cli, '
            'config, el laboratorio, consultas, features en DuckDB, lote, ranker con LightGBM, calibrar e informe; debajo, otro proceso, reco servir, con api.py. '
            'A la derecha, la carpeta datos, la memoria de la API y, afuera, GroupLens. Siete flechas numeradas: el comando, la descarga, los archivos que se '
            'leen y escriben, curl que pide a la API, la API que carga su memoria, fallas.py y las pruebas.')
    return svg(f, 770, 468, 'El ranker: qué corre dónde y qué viaja por cada flecha', desc, '\n'.join(b))


add(figure(arch(), '<b>Figura ML05.1.</b> Todo lo que vas a armar. Lo único que sale a Internet es la descarga de MovieLens, una vez.', arch=True))
add('<p>Cada flecha numerada es una conversación entre dos piezas:</p>\n')
add(table(['#', 'De → a', 'Protocolo y formato', 'Ejemplo', 'Con qué permiso'], [
    ['1', 'terminal → <code>cli.py</code>', 'un proceso nuevo; los argumentos llegan como texto', '<code>uv run reco features</code>', 'tu usuario del sistema'],
    ['2', 'el laboratorio → GroupLens', 'HTTPS al 443, <code>GET</code> de dos archivos', '<code>ml-latest-small.zip</code> y su <code>.md5</code>', 'ninguno: son públicos'],
    ['3', 'el proceso → <code>datos/</code>', 'archivos Parquet, modelos de LightGBM en texto, la curva en JSON y CSV', '<code>features/por-usuario/entrenar.parquet</code>', 'tu usuario, dentro del proyecto'],
    ['4', 'curl → <code>api.py</code>', 'HTTP/1.1 en <code>127.0.0.1:8000</code>, JSON', '<code>GET /v1/usuarios/1/ranking?k=10</code>', 'ninguno, y por eso escucha solo en <code>127.0.0.1</code>'],
    ['5', '<code>api.py</code> → su memoria', 'lee de <code>datos/</code> una vez, en la primera request', 'el entrenamiento, las películas y el booster', 'solo lectura'],
    ['6', '<code>fallas.py</code> → el paquete', '<code>import</code>', '<code>lote.guardar(MODO, fuga=True)</code>', 'tu usuario'],
    ['7', '<code>tests/</code> → el paquete', '<code>import</code> en el mismo proceso', '<code>TestClient(api.app)</code> con seis eventos', 'ninguno: no leen <code>datos/</code>'],
]))
add('<p>La frontera es tu máquina. El único puerto abierto es el 8000 de la API, en <code>127.0.0.1</code> y sin credenciales. Lo único que cruza la frontera es la descarga, hacia adentro. DuckDB no es un servidor: es una librería que corre dentro del proceso y consulta tablas que están en memoria.</p>\n')

add('<h3 id="excusa-viaje">El viaje, por adelantado</h3>\n')
add('<p>Arriba se arma y se entrena; abajo se sirve. La versión con cada salto está en <a href="#viaje">El viaje de un dato</a>.</p>\n')
add(figure(flow('fml05v0', 'El ranker en ocho pasos',
                'Arriba: cada persona se vuelve una consulta con un instante; DuckDB arma sus 200 candidatos con features; LightGBM aprende a ordenarlos; la curva isotónica corrige las probabilidades. '
                'Abajo: la API recibe un usuario, arma las mismas features en ese instante, puntúa y devuelve los primeros k.',
                [('Consultas', 'quién y en qué t'), ('Features', '200 filas por consulta'), ('Entrenar', 'binario y LambdaMART'), ('Calibrar', 'isotónica'),
                 ('Pedido', 'usuario y k'), ('Features', 'la misma función'), ('Puntuar', 'booster'), ('Cortar', 'los k primeros')]),
              '<b>Figura ML05.2.</b> El entrenamiento y el servicio. La segunda caja y la sexta son la misma función: ahí se juega el skew.'))

# ---------------------------------------------------------------- antes de empezar
add('<h2 id="antes">Antes de empezar</h2>\n')
add('<h3 id="ae-repaso">Lo que viene de ML00, ML01 y ML04</h3>\n')
add('<p>Seis ideas de las guías anteriores vuelven aquí. El <a href="#paso-laboratorio">paso 1</a> trae el laboratorio completo, así que esta guía funciona sola.</p>\n')
add(figure(cards('fml05r', 'Lo que vuelve de ML00, ML01 y ML04', 'Seis tarjetas: la partición por tiempo, las métricas, la línea base, los intervalos, los candidatos y la API, cada una con lo que se vio y cómo vuelve.', [
    ('Partición por tiempo', 'El pasado entrena y el futuro examina (ML00).', 'Ahora se aplica dentro de cada fila: cada feature ve solo lo anterior a su consulta.'),
    ('Las métricas', 'Recall@k y NDCG@k con listas (ML00).', 'NDCG@10 es la principal: el ranker existe para cambiar el orden.'),
    ('La línea base', 'Contar positivos por película (ML01).', 'Es la fila de referencia y también el generador de candidatos.'),
    ('Intervalos pareados', 'La diferencia usuario por usuario, con bootstrap (ML01).', 'Cada ranker se compara con el conteo sobre las mismas personas.'),
    ('Candidatos y ranking', 'ML04 juntaba 100 candidatos sin ordenarlos.', 'Esta es la etapa que falta: recibe candidatos y decide el orden.'),
    ('Una API de recomendaciones', 'FastAPI con dependencias que se reemplazan en las pruebas (ML01).', 'La misma forma, y ahora calcula features en cada request.'),
]), '<b>Figura ML05.R.</b> Lo que vuelve, y dónde.'))
add(table(['Idea', 'Dónde se explica', 'Dónde la usas aquí'], [
    ['La partición por tiempo', f'<a href="{ML0}#ae-particion">ML00, El pasado entrena y el futuro examina</a>', '<a href="#paso-consultas">Paso 2</a>'],
    ['Las métricas', f'<a href="{ML0}#ae-metricas">ML00, Recall@k, NDCG@k y cobertura</a>', '<a href="#paso-informe">Paso 7</a>'],
    ['La línea base', f'<a href="{ML1}#ae-popular">ML01, Cuatro maneras de contar lo popular</a>', '<a href="#paso-features">Paso 3</a>'],
    ['Los intervalos', f'<a href="{ML1}#ae-pareada">ML01, la diferencia pareada</a>', '<a href="#paso-informe">Paso 7</a>'],
    ['Candidatos antes del orden', f'<a href="{ML4}#excusa">ML04, la excusa</a>', '<a href="#ae-consulta">Una consulta y sus candidatos</a>'],
    ['La API', f'<a href="{ML1}#ae-fastapi">ML01, FastAPI</a>', '<a href="#paso-api">Paso 8</a>'],
]))

add('<h3 id="ae-instalar">Qué tienes que tener instalado</h3>\n')
add(table(['Herramienta', 'Para qué', 'Cómo comprobarlo'], [
    ['Git Bash, solo en Windows', 'Los comandos de la guía son de bash.', '<code>bash --version</code>'],
    ['uv', 'Instala Python 3.13 y las dependencias.', '<code>uv --version</code>'],
    ['OpenMP, solo en macOS', 'LightGBM lo necesita para usar varios núcleos.', '<code>brew list libomp</code>'],
    ['curl', 'Pedirle un ranking a la API.', '<code>curl --version</code>'],
]))
add(f'<p>Cómo se instalan la terminal y uv está en <a href="{ML0}#ae-terminal">Antes de empezar de ML00</a>. En macOS, el paquete de LightGBM en PyPI pide la librería OpenMP, que se instala con <code>brew install libomp</code> {DOC}. Crea la carpeta del proyecto y entra:</p>\n')
add(code('bash', 'mkdir ml05-ranker\ncd ml05-ranker'))

add('<h3 id="ae-lamina">Los términos de la guía</h3>\n')
add(figure(plate('fml05l', 'Lámina ML05.A: los términos del ranking',
                 'Doce términos en una rejilla: consulta, candidato, etiqueta, feature, join point-in-time, fuga, árboles con boosting, LambdaMART, grupo, calibración, ECE y skew.',
                 [('Consulta', '(usuario, t)'), ('Candidato', 'fila a ordenar'), ('Etiqueta y', '0 o 1'),
                  ('Feature', 'pop_30d, afinidad'), ('Point-in-time', 'solo ts < t'), ('Fuga', 'ts ≥ t'),
                  ('Boosting', 'árbol + árbol + …'), ('LambdaMART', 'pares y ΔNDCG'), ('Grupo', 'filas por consulta'),
                  ('Calibración', '0.3 = 3 de cada 10'), ('ECE', '|predicho − observado|'), ('Skew', 'lote ≠ servicio')], 'gpu'),
              '<b>Lámina ML05.A.</b> Los doce términos. La clave de abajo dice dónde se explica cada uno.'))
add(plate_key([
    ('Consulta', 'Una persona en un instante t: «¿qué le muestro ahora?». Todo lo que la describe se calcula con lo anterior a t.', 'ae-consulta', 'Una consulta y sus candidatos'),
    ('Candidato', 'Una película que se puede mostrar en esa consulta. Cada par consulta y candidato es una fila.', 'ae-consulta', 'Una consulta y sus candidatos'),
    ('Etiqueta', 'Lo que se quiere predecir: 1 si la persona calificó esa película con 4 o más después de t.', 'ae-consulta', 'Una consulta y sus candidatos'),
    ('Feature', 'Un número que describe la película, la persona o la pareja. Esta guía usa diez.', 'ae-pit', 'Point-in-time'),
    ('Join point-in-time', 'Unir a cada fila el valor que la tabla de la derecha tenía justo antes de t.', 'ae-pit', 'Point-in-time'),
    ('Fuga', 'Una feature que usa información que no existía al recomendar.', 'ae-pit', 'Point-in-time'),
    ('Boosting', 'Sumar árboles chicos, cada uno corrigiendo el error de los anteriores.', 'ae-arboles', 'Árboles y boosting'),
    ('LambdaMART', 'Boosting que aprende el orden dentro de cada consulta, pesando cada par por cuánto cambia el NDCG.', 'ae-lambdamart', 'Aprender a ordenar'),
    ('Grupo', 'Cuántas filas seguidas pertenecen a una misma consulta. LambdaMART lo necesita.', 'ae-lambdamart', 'Aprender a ordenar'),
    ('Calibración', 'Que la probabilidad predicha coincida con la frecuencia observada.', 'ae-calibracion', 'Calibración'),
    ('ECE', 'La distancia media entre lo predicho y lo observado, cubeta por cubeta.', 'ae-calibracion', 'Calibración'),
    ('Skew', 'La misma feature calculada distinto al entrenar y al servir.', 'ae-skew', 'El mismo cálculo dos veces'),
]))

# ---------- consulta
add('<h3 id="ae-consulta">Una consulta y sus candidatos</h3>\n')
add(analogy('Un examen de opción múltiple que se arma a posteriori. Eliges un momento del pasado de alguien, te tapas los ojos para todo lo que vino después, propones 200 películas y luego destapas: las que de verdad calificó bien son las respuestas correctas.'))
add('<p>El ranker no aprende de calificaciones sueltas: aprende de <b>listas</b>. Cada <b>consulta</b> es una persona y un instante t. Para ella se arman 200 candidatos y cada uno es una fila con diez features y una etiqueta: 1 si la persona calificó esa película con 4 o más <b>después</b> de t. Para entrenar, el instante se saca del propio entrenamiento: el último 10&#8239;% de los eventos de cada persona hace de futuro. Para medir, t es el primer evento de prueba.</p>\n')


def consulta_fig():
    f = 'fml05q'
    b = []
    b.append(text(20, 26, 'la historia de una persona, en orden de tiempo', 'dg-group'))
    b.append('<path class="dg-edge" d="M20 70 H460 M508 70 H620"/><path class="dg-edge" d="M668 70 H750" marker-end="url(#fml05qa)"/>')
    for x, lab, cls in [(60, '5.0', 'dg-box'), (140, '3.0', 'dg-box'), (220, '4.5', 'dg-box'), (300, '2.0', 'dg-box'),
                        (460, '4.0', 'dg-ok'), (540, '3.5', 'dg-box'), (620, '5.0', 'dg-ok')]:
        b.append(f'<rect class="{cls}" x="{x}" y="52" width="48" height="36" rx="6"/>')
        b.append(text(x + 24, 75, lab, 'dg-small', 'middle'))
    b.append('<path class="dg-feedback" d="M404 40 V150"/>')
    b.append(text(404, 30, 't', 'dg-group', 'middle'))
    b.append(text(196, 112, 'ts < t: sirve para las features', 'dg-small', 'middle'))
    b.append(text(580, 112, 'ts ≥ t: solo para las etiquetas', 'dg-small', 'middle'))
    b.append(box(20, 150, 230, 52, 'features', 'lo que se sabe en t', 'db'))
    b.append(box(290, 150, 230, 52, '200 candidatos', 'populares sin ver', 'service'))
    b.append(box(560, 150, 190, 52, 'y = 1', 'los dos 4 o más', 'service', cls='dg-ok'))
    b.append(edge(f, 'M135 122 V148'))
    b.append(edge(f, 'M655 122 V148'))
    b.append(edge(f, 'M250 176 H288'))
    return svg(f, 770, 214, 'Una consulta: el instante t separa features de etiquetas',
               'Una línea de tiempo con siete calificaciones. Un corte vertical marca t. Las cuatro de la izquierda sirven para calcular features y candidatos; de las tres de la derecha, las dos con 4.0 y 5.0 son las etiquetas positivas.', '\n'.join(b))


add(figure(consulta_fig(), '<b>Figura ML05.3.</b> Una consulta. La línea de t es la regla de toda la guía: a la izquierda se calcula, a la derecha solo se corrige.'))
add(callout('tradeoff', 'El techo lo ponen los candidatos', '<p>Si una película que la persona calificó bien no está entre los 200, ningún ranker la puede mostrar. Por eso el paso 4 imprime <code>recall_de_candidatos</code>: la fracción de positivos que entró en la lista, promediada por consulta. Es el máximo recall al que puede aspirar la etapa siguiente.</p>'))

# ---------- point in time
add('<h3 id="ae-pit">Point-in-time: lo que se sabía en t</h3>\n')
add(analogy('Un diario viejo. Para saber qué pensaba la gente el 10 de enero, lees la edición del 10, no la enciclopedia que se escribió después.'))
add(f'<p>Una tabla de acumulados guarda, para cada película y cada instante en que hubo algún evento, cuántos positivos llevaba hasta entonces. El <b>ASOF JOIN</b> de DuckDB une cada fila de la izquierda con la <b>última</b> fila de la derecha que cumple una desigualdad {DOC}: con <code>q.t &gt; a.ts</code>, toma el acumulado vigente justo antes de t. Es el join point-in-time de <a href="{M43}#feature-store">M43</a>, en una línea de SQL.</p>\n')


def pit_fig():
    f = 'fml05p'
    b = []
    b.append(text(20, 26, 'película 3: acumulado de positivos', 'dg-group'))
    b.append('<path class="dg-edge" d="M20 86 H750" marker-end="url(#fml05pa)"/>')
    for x, d, v, cls in [(60, '2 ene 03:00', 'pos_acum 1', 'dg-box'), (220, '3 ene 12:00', 'pos_acum 2', 'dg-ok'),
                         (560, '15 ene 00:00', 'pos_acum 3', 'dg-bad')]:
        b.append(f'<rect class="{cls}" x="{x}" y="48" width="130" height="36" rx="6"/>')
        b.append(text(x + 65, 71, v, 'dg-small dg-mono', 'middle'))
        b.append(text(x + 65, 106, d, 'dg-tiny', 'middle'))
    b.append('<path class="dg-feedback" d="M450 36 V150"/>')
    b.append(text(450, 26, 't = 10 ene 00:00', 'dg-group', 'middle'))
    b.append(box(200, 150, 230, 46, 'ASOF toma 2', 'la última con ts < t', 'db'))
    b.append(edge(f, 'M285 114 V148'))
    b.append(text(625, 140, 'un join sin fecha tomaría 3:', 'dg-small', 'middle'))
    b.append(text(625, 158, 'eso es la fuga', 'dg-small', 'middle'))
    return svg(f, 770, 210, 'El join point-in-time sobre la película 3',
               'Tres acumulados de la película 3 en el tiempo: 1 el 2 de enero, 2 el 3 de enero y 3 el 15 de enero. La consulta es del 10 de enero. El ASOF JOIN toma el 2; un join sin condición de fecha tomaría el 3, que todavía no existía.', '\n'.join(b))


add(figure(pit_fig(), '<b>Figura ML05.4.</b> Los números de <code>tests/conftest.py</code>. La prueba del paso 3 exige <code>pop_total = 2</code> en esta consulta.'))
add(figure(ficha('fml05f1', 'el join point-in-time', 'Las consultas (usuario, t) y la tabla de eventos con su instante.',
                 'Para cada fila, toma el último acumulado anterior a t.', 'Diez features por par, calculables en el momento de servir.',
                 ['consulta: t = 10 ene; película 3', '→ pop_total = 2, media_item = 4.25'], 'La métrica offline sube y el modelo empeora al servir: la falla 1.',
                 'reco/features.py, paso 3'),
              '<b>Figura ML05.5.</b> La ficha del join point-in-time.'))
add(table(['Feature', 'De quién', 'Qué es'], [
    ['<code>pos_cand</code>', 'candidato', 'El puesto en la lista de populares de ese instante, de 1 a 200.'],
    ['<code>pop_total</code> y <code>pop_30d</code>', 'película', 'Positivos hasta t, y los de los últimos 30 días.'],
    ['<code>media_item</code>', 'película', 'La calificación media hasta t.'],
    ['<code>edad_dias</code>', 'película', 'Días desde su primera calificación.'],
    ['<code>n_usuario</code> y <code>media_usuario</code>', 'persona', 'Cuántas calificó y con qué media.'],
    ['<code>dias_desde_ultima</code>', 'persona', 'Cuánto hace que no califica nada.'],
    ['<code>vistas_dia</code>', 'persona', 'Cuántas calificó hoy, según el calendario de una zona horaria.'],
    ['<code>afinidad</code>', 'pareja', 'La fracción de los positivos de la persona que comparte el género más afín de la película.'],
]))

# ---------- arboles
add('<h3 id="ae-arboles">Árboles y boosting</h3>\n')
add(analogy('Un equipo de correctores. El primero hace una estimación gruesa; el segundo mira solo lo que el primero erró y lo corrige un poco; el tercero corrige lo que queda. Ninguno es muy listo, y la suma sí.'))
add(f'<p>Un árbol de decisión hace preguntas sobre las features («¿<code>pop_30d</code> mayor que 5?») y termina en una hoja con un número. El <dfn data-term="gbdt">GBDT</dfn> suma muchos árboles chicos: cada uno se ajusta al error que dejaron los anteriores. LightGBM es la librería, y es la base de la mayoría de los rankers sobre tablas (<a href="{M46}#arboles">M46</a>). No hace falta escalar las features ni llenar los huecos.</p>\n')


def arboles_fig():
    f = 'fml05t'
    b = []
    for i, (q, a, c) in enumerate([('pop_30d > 5', '+0.8', '−0.4'), ('afinidad > 0.5', '+0.3', '−0.1'), ('pos_cand > 50', '−0.2', '+0.1')]):
        x = 20 + i * 210
        b.append(f'<rect class="dg-layer" style="--c: var(--l-gpu)" x="{x + 30}" y="20" width="130" height="36" rx="6"/>')
        b.append(text(x + 95, 43, q, 'dg-small dg-mono', 'middle'))
        b.append(edge(f, f'M{x + 70} 56 L{x + 40} 92'))
        b.append(edge(f, f'M{x + 120} 56 L{x + 150} 92'))
        for dx, lab, val in [(5, 'sí', a), (115, 'no', c)]:
            b.append(f'<rect class="dg-box" x="{x + dx}" y="94" width="70" height="32" rx="6"/>')
            b.append(text(x + dx + 35, 115, val, 'dg-small dg-mono', 'middle'))
            b.append(text(x + dx + 35, 142, lab, 'dg-tiny', 'middle'))
        b.append(text(x + 95, 164, f'árbol {i + 1}', 'dg-tiny', 'middle'))
        if i < 2:
            b.append(text(x + 205, 115, '+', 'dg-big', 'middle'))
    b.append(box(645, 60, 110, 46, 'puntaje', 'la suma', 'service'))
    b.append(edge(f, 'M625 110 H643'))
    b.append(text(20, 192, 'una fila que responde sí, sí, no: 0.8 + 0.3 + 0.1 = 1.2', 'dg-small'))
    return svg(f, 770, 204, 'Tres árboles que se suman',
               'Tres árboles de una pregunta cada uno, con un número en cada hoja. El puntaje de una fila es la suma de las hojas donde cae: 0.8 más 0.3 más 0.1 da 1.2. Los números son de ejemplo.', '\n'.join(b))


add(figure(arboles_fig(), '<b>Figura ML05.6.</b> Boosting en tres árboles inventados. Los tuyos serán 200, con hasta 31 hojas cada uno.'))
add(f'<p>Con el objetivo <code>binary</code>, la suma pasa por una sigmoide y sale una probabilidad, y los árboles se ajustan para bajar el <dfn data-term="log-loss">log loss</dfn>. Cada fila se juzga sola: al binario no le importa en qué lista estaba.</p>\n')

# ---------- lambdamart
add('<h3 id="ae-lambdamart">Aprender a ordenar: LambdaMART</h3>\n')
add(analogy('Ordenar una estantería en la que solo se mira el primer estante. Intercambiar dos libros arriba cambia mucho lo que la gente ve; intercambiar dos en el fondo, casi nada. Conviene gastar el esfuerzo arriba.'))
add(f'<p>El <dfn data-term="learning-to-rank">learning to rank</dfn> cambia la pregunta: en lugar de «¿cuánto vale esta fila?», «¿cuál de estas dos va primero?». <dfn data-term="lambdamart">LambdaMART</dfn> toma cada par de un positivo y un negativo <b>de la misma consulta</b> y empuja sus puntajes, con una fuerza proporcional a cuánto cambiaría el <dfn data-term="ndcg">NDCG</dfn> si se intercambiaran (<a href="{M46}#ltr">M46</a>). El puntaje que sale sirve para ordenar y para nada más: no es una probabilidad.</p>\n')


def lambda_fig():
    f = 'fml05m'
    b = []
    for i, (rel, lab) in enumerate([(0, 'negativa'), (0, 'negativa'), (1, 'positiva')]):
        y = 36 + i * 46
        b.append(text(36, y + 24, str(i + 1), 'dg-num', 'middle'))
        b.append(f'<rect class="{"dg-ok" if rel else "dg-box"}" x="60" y="{y}" width="150" height="36" rx="6"/>')
        b.append(text(135, y + 23, lab, 'dg-small', 'middle'))
    b.append(text(20, 24, 'la lista de hoy: NDCG = 0.5', 'dg-group'))
    b.append(box(330, 36, 420, 46, 'subir la positiva del 3 al 1', 'NDCG pasa de 0.5 a 1.0: |Δ| = 0.5', 'service'))
    b.append(box(330, 128, 420, 46, 'subir la positiva del 3 al 2', 'NDCG pasa de 0.5 a 0.6309: |Δ| = 0.1309', 'cache'))
    b.append(edge(f, 'M212 148 C280 148 270 59 328 59'))
    b.append(edge(f, 'M212 158 H328'))
    return svg(f, 770, 188, 'El peso de cada par en LambdaMART',
               'Una lista de tres con la positiva en el tercer puesto, NDCG 0.5. Intercambiarla con la primera subiría el NDCG a 1.0, un cambio de 0.5; con la segunda, a 0.6309, un cambio de 0.1309. El primer par pesa casi cuatro veces más.', '\n'.join(b))


add(figure(lambda_fig(), '<b>Figura ML05.7.</b> La cuenta: el DCG de una positiva en el puesto p es 1 / log2(p + 1), que da 1 en el primero, 0.6309 en el segundo y 0.5 en el tercero.'))
add(callout('def', 'Matemática de por medio: el NDCG de esas listas', '<p>Con un solo positivo, la lista ideal lo pone primero y su DCG es 1, así que el NDCG es el DCG mismo: 1 / log2(4) = 0.5 en el tercer puesto, 1 / log2(3) = 0.6309 en el segundo y 1 en el primero.</p>'))
add(f'<p>Para saber qué filas son de la misma consulta, LightGBM no recibe una columna: recibe una lista de tamaños, los <b>grupos</b> {DOC}. Si las filas son de las consultas 5, 5, 7, 7, 7 y 9, los grupos son [2, 3, 1]. Las filas de una consulta tienen que venir juntas. Si no, LightGBM corta la tabla por los tamaños que le diste, mezcla personas y entrena sin quejarse: la falla 3.</p>\n')

# ---------- calibracion
add('<h3 id="ae-calibracion">Calibración</h3>\n')
add(analogy('Un pronóstico del tiempo. Si dice 30&#8239;% de lluvia, lo honesto es que llueva 3 de cada 10 veces que lo dice, no 1 ni 6.'))
add(f'<p>Un modelo puede ordenar bien y mentir en los números. Si la probabilidad se usa para algo más que ordenar (multiplicarla por un precio, combinarla con otra tarea, poner un umbral), tiene que estar <dfn data-term="calibracion-probabilidad">calibrada</dfn> (<a href="{M46}#calibracion">M46</a>). La <b>regresión isotónica</b> aprende, sobre consultas que el modelo no usó para entrenar, una función que nunca baja y que acerca cada puntaje a la frecuencia observada.</p>\n')


def iso_fig():
    f = 'fml05i'
    b = []
    b.append(text(20, 24, 'cuatro filas ordenadas por puntaje', 'dg-group'))
    for i, (p, y, c) in enumerate([('0.1', '0', '0'), ('0.2', '1', '0.5'), ('0.3', '0', '0.5'), ('0.4', '1', '1')]):
        x = 150 + i * 150
        b.append(f'<rect class="dg-box" x="{x}" y="36" width="120" height="32" rx="6"/>')
        b.append(text(x + 60, 57, p, 'dg-small dg-mono', 'middle'))
        b.append(f'<rect class="{"dg-ok" if y == "1" else "dg-box"}" x="{x}" y="82" width="120" height="32" rx="6"/>')
        b.append(text(x + 60, 103, y, 'dg-small dg-mono', 'middle'))
        b.append(f'<rect class="dg-layer" style="--c: var(--l-gpu)" x="{x}" y="128" width="120" height="32" rx="6"/>')
        b.append(text(x + 60, 149, c, 'dg-small dg-mono', 'middle'))
    for y, lab in [(57, 'puntaje'), (103, 'lo que pasó'), (149, 'calibrado')]:
        b.append(text(20, y, lab, 'dg-small'))
    b.append(text(20, 190, 'la 2 y la 3 están al revés (1 antes que 0): se juntan y las dos valen (1 + 0) / 2 = 0.5', 'dg-small'))
    return svg(f, 770, 204, 'Regresión isotónica a mano',
               'Cuatro puntajes, 0.1 a 0.4, con resultados 0, 1, 0 y 1. Como la función no puede bajar, la segunda y la tercera se juntan y valen 0.5. El resultado es 0, 0.5, 0.5 y 1.', '\n'.join(b))


add(figure(iso_fig(), '<b>Figura ML05.8.</b> La isotónica junta los vecinos que van al revés y les pone su promedio. Entre punto y punto, esta guía interpola en línea recta.'))
add(f'<p>Se mide de dos maneras. El <b>log loss</b> castiga cada probabilidad por lo lejos que quedó del resultado (<a href="{M46}#metricas-logloss">M46</a>). El <b>ECE</b> agrupa las filas en diez cubetas según lo predicho y promedia la distancia entre lo predicho y lo observado, pesada por cuántas filas hay en cada una.</p>\n')
add(callout('def', 'Matemática de por medio: un ECE a mano', '<p>Cuatro filas con predicciones 0.1, 0.1, 0.9 y 0.9 y resultados 0, 0, 1 y 1. Hay dos cubetas, con media fila cada una. En la de abajo se predijo 0.1 y se observó 0; en la de arriba, 0.9 contra 1. ECE = 0.5 × 0.1 + 0.5 × 0.1 = 0.1.</p>'))

# ---------- skew
add('<h3 id="ae-skew">El mismo cálculo dos veces</h3>\n')
add(analogy('Dos cocineros siguen la misma receta, pero uno mide en tazas grandes y otro en chicas. Nadie se equivoca al leer, y el plato sale distinto.'))
add(f'<p>El <dfn data-term="training-serving-skew">training-serving skew</dfn> es que la feature con la que el modelo entrenó no sea la que recibe al servir (<a href="{M43}#skew">M43</a>). El ejemplo de esta guía es «hoy»: <code>vistas_dia</code> cuenta lo calificado el mismo día del calendario, y el día cambia según la zona horaria. Los instantes se guardan en UTC; el lote cuenta los días en UTC, y un servicio que los cuente en Ciudad de México da otro número sin dar ningún error.</p>\n')


def zona_fig():
    f = 'fml05z'
    b = []
    b.append(text(20, 26, 'un evento y una consulta, vistos desde dos zonas', 'dg-group'))
    for i, (z, ev, q, res, cls) in enumerate([('UTC', 'evento: 2 ene 03:00', 'consulta: 2 ene 08:00', 'mismo día: vistas_dia = 1', 'dg-ok'),
                                            ('America/Mexico_City', 'evento: 1 ene 21:00', 'consulta: 2 ene 02:00', 'otro día: vistas_dia = 0', 'dg-bad')]):
        y = 40 + i * 64
        b.append(text(20, y + 29, z, 'dg-small'))
        for x, t in [(180, ev), (370, q)]:
            b.append(f'<rect class="dg-box" x="{x}" y="{y}" width="170" height="46" rx="6"/>')
            b.append(text(x + 85, y + 29, t, 'dg-tiny dg-mono', 'middle'))
        b.append(f'<rect class="{cls}" x="560" y="{y}" width="190" height="46" rx="6"/>')
        b.append(text(655, y + 29, res, 'dg-tiny', 'middle'))
        b.append(edge(f, f'M540 {y + 23} H558'))
    return svg(f, 770, 178, 'La zona horaria cambia una feature',
               'El mismo evento y la misma consulta. En UTC caen el mismo día, 2 de enero, y vistas_dia vale 1. En Ciudad de México, seis horas atrás, el evento es del 1 de enero y vistas_dia vale 0.', '\n'.join(b))


add(figure(zona_fig(), '<b>Figura ML05.9.</b> Los datos de <code>test_el_dia_depende_de_la_zona</code>. La falla 2 lo provoca con todo el conjunto.'))
