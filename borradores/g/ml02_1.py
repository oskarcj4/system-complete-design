# ML02, parte 1: objetivos, la excusa con la arquitectura, el viaje corto y Antes de empezar.

add(objectives([
    'Calcular, con una sola multiplicación de matrices dispersas, cuántos usuarios tienen en común cada par de películas.',
    'Medir ese conteo de cuatro maneras (conteo, coseno, Jaccard y lift) y saber qué premia cada una.',
    'Usar un soporte mínimo para que dos películas raras que coincidieron una vez no lleguen arriba.',
    'Recomendar sumando las vecinas de lo que a alguien le gustó, y medirlo contra la línea base de ML01 con intervalos.',
    'Servir las vecinas desde Redis con una clave versionada, y seguir respondiendo si Redis se cae.',
]))

# ---------------------------------------------------------------- la excusa
add('<h2 id="excusa">La excusa</h2>\n')
add(f'<p>La página de una película dice «quienes vieron esta también vieron». No hay un modelo entrenado detrás: hay una cuenta. Para cada par de películas, cuántas personas tienen las dos entre sus favoritas. Es el <dfn data-term="item-item">filtrado colaborativo ítem a ítem</dfn> de <a href="{M44}#item-item">M44</a>, el que Amazon publicó en 2003 para su «customers who bought this also bought» {DOC}, y sigue siendo la primera versión de casi cualquier recomendador de «comprados juntos».</p>\n')
add(f'<p>La cuenta se hace para todos los pares a la vez con una multiplicación: si M es la matriz usuario-película de ML00, con un 1 por cada positivo, entonces MᵀM tiene en la celda (i, j) cuántos usuarios dieron positivo a i y a j. El trabajo de verdad está en lo que viene después: un conteo crudo pone a las películas que todos vieron como vecinas de todas, y hay que dividirlo por algo. Esta guía prueba cuatro maneras de medir, ve cómo cada una se equivoca a su modo, y las mide con el laboratorio de ML00 contra la línea base de <a href="{ML1}">ML01</a>, el conteo de lo popular.</p>\n')
add('<p>Al final, las 50 vecinas de cada película se guardan en Parquet y se publican en Redis, y una API las sirve. A diferencia de ML01, la lista depende de la película que pides, así que hay una por película: se calculan todas de una vez, de noche, y la API solo lee.</p>\n')


def arch():
    f = 'fml021'
    b = []
    b.append('<rect class="dg-frame" x="8" y="8" width="596" height="484" rx="8"/>')
    b.append(text(20, 482, 'tu máquina', 'dg-group'))
    b.append(box(24, 50, 140, 46, 'tu terminal', 'uv run reco …', 'client', 'terminal'))
    b.append(f'<g data-part="fallas"><rect class="dg-warnbox" x="24" y="190" width="140" height="44" rx="6"/>'
             + text(94, 209, 'fallas.py', 'dg-label', 'middle') + text(94, 224, 'fuga y raras', 'dg-tiny', 'middle') + '</g>')
    b.append(f'<g data-part="tests"><rect class="dg-box" x="24" y="262" width="140" height="44" rx="6"/>'
             + text(94, 281, 'tests/', 'dg-label', 'middle') + text(94, 296, 'pytest, caché falsa', 'dg-tiny', 'middle') + '</g>')
    b.append(box(24, 399, 140, 46, 'curl', 'HTTP :8000', 'client', 'curl'))
    b.append('<rect class="dg-frame" x="184" y="32" width="206" height="290" rx="8"/>')
    b.append(text(196, 48, 'proceso de Python (uv run reco)', 'dg-group'))
    items = [('cli', 58, 'cli.py', 'comandos', 'service'), ('config', 90, 'config.py', 'rutas y constantes', None),
             ('laboratorio', 122, 'laboratorio', 'de ML00 y ML01', 'service'), ('vecinos', 154, 'vecinos.py', 'MᵀM y medidas', 'gpu'),
             ('comprados', 186, 'comprados.py', 'suma vecinas', 'gpu'), ('informe', 218, 'informe.py', 'contra el conteo', 'service'),
             ('barrido', 250, 'barrido.py', 'soportes', 'service'), ('publicar', 282, 'publicar.py', 'a Redis', 'cache')]
    for part, y, lab, sub, layer in items:
        rect = (f'<rect class="dg-layer" x="196" y="{y}" width="186" height="26" rx="6" style="--c: var(--l-{layer})"/>' if layer
                else f'<rect class="dg-box" x="196" y="{y}" width="186" height="26" rx="6"/>')
        b.append(f'<g data-part="{part}">{rect}' + text(204, y + 17, lab, 'dg-small') + text(374, y + 17, sub, 'dg-tiny', 'end') + '</g>')
    b.append('<rect class="dg-frame" x="184" y="372" width="206" height="90" rx="8"/>')
    b.append(text(196, 388, 'otro proceso (reco servir)', 'dg-group'))
    b.append(box(196, 400, 186, 46, 'api.py', 'uvicorn en 127.0.0.1', 'service', 'api'))
    b.append('<rect class="dg-frame" x="410" y="32" width="180" height="200" rx="8"/>')
    b.append(text(422, 48, 'datos/', 'dg-group'))
    ds = [('crudo', 58, 'crudo/', 'zip y CSV'), ('parquet', 90, 'parquet/', 'ratings, películas'),
          ('particion', 122, 'particion/', 'train y test'), ('dvecinas', 154, 'vecinas/', 'Parquet'),
          ('dinforme', 186, 'informe/', 'CSV')]
    for part, y, lab, sub in ds:
        b.append(f'<g data-part="{part}"><rect class="dg-layer" x="422" y="{y}" width="156" height="26" rx="6" style="--c: var(--l-db)"/>'
                 + text(430, y + 17, lab, 'dg-small') + text(570, y + 17, sub, 'dg-tiny', 'end') + '</g>')
    b.append(box(422, 400, 156, 46, 'Redis en Docker', '127.0.0.1:56380', 'cache', 'redis'))
    b.append(box(626, 60, 130, 46, 'GroupLens', 'HTTPS, una vez', 'external', 'grouplens'))
    b.append(edge(f, 'M164 72 H194'))
    b.append(edge(f, 'M382 132 H398 V20 H690 V58'))
    b.append(edge(f, 'M382 135 H420'))
    b.append(edge(f, 'M382 167 H420'))
    b.append(edge(f, 'M382 231 H400 V199 H420'))
    b.append(edge(f, 'M164 422 H194'))
    b.append(edge(f, 'M382 412 H396 V250 H500 V234'))
    b.append(edge(f, 'M382 434 H420'))
    b.append(edge(f, 'M164 212 H182'))
    b.append(edge(f, 'M164 284 H182'))
    b.append(edge(f, 'M382 295 H406 V408 H420'))
    for n, x, y in [(1, 178, 58), (2, 540, 20), (3, 401, 120), (4, 401, 155), (5, 412, 214), (6, 178, 408),
                    (7, 470, 262), (8, 401, 448), (9, 174, 198), (10, 174, 270), (11, 418, 330)]:
        b.append(pin(n, x, y))
    desc = ('Todo corre en tu máquina. A la izquierda, tu terminal, fallas.py, las pruebas y curl. En el centro, un proceso de Python, '
            'uv run reco, con cli, config, el laboratorio de ML00 y ML01, vecinos, comprados, informe, barrido y publicar; debajo, otro proceso, '
            'reco servir, con api.py. A la derecha, la carpeta datos con crudo, parquet, particion, vecinas e informe, y un Redis en Docker en '
            '127.0.0.1:56380. Fuera, GroupLens. Once flechas numeradas: el comando, la descarga, el laboratorio que escribe, vecinos que escribe '
            'sus Parquet, informe que escribe su CSV, curl que pide a la API, la API que lee los Parquet, la API que lee y escribe Redis, fallas.py, '
            'las pruebas y publicar, que sube todo a Redis.')
    return svg(f, 770, 500, 'Comprados juntos: qué corre dónde y qué viaja por cada flecha', desc, '\n'.join(b))


add(figure(arch(), '<b>Figura ML02.1.</b> Todo lo que vas a armar. <code>uv run reco vecinos</code> calcula y termina; '
           '<code>uv run reco servir</code> queda escuchando. Lo único que sale a Internet es la descarga del laboratorio, una vez.', arch=True))
add('<p>Cada flecha numerada es una conversación entre dos piezas:</p>\n')
add(table(['#', 'De → a', 'Protocolo y formato', 'Ejemplo', 'Con qué permiso'], [
    ['1', 'terminal → <code>cli.py</code>', 'un proceso nuevo; los argumentos llegan como texto', '<code>uv run reco vecinos --medida coseno</code>', 'tu usuario del sistema'],
    ['2', 'el laboratorio → GroupLens', 'HTTPS al 443, <code>GET</code> de dos archivos', '<code>ml-latest-small.zip</code> y su <code>.md5</code>', 'ninguno: son públicos'],
    ['3', 'el laboratorio → <code>datos/</code>', 'archivos: zip, CSV y Parquet', '<code>particion/por-usuario/train.parquet</code>', 'tu usuario, dentro del proyecto'],
    ['4', '<code>vecinos.py</code> → <code>datos/vecinas</code>', 'un Parquet por medida y soporte', '<code>vecinas/por-usuario/coseno-s3.parquet</code>', 'tu usuario'],
    ['5', '<code>informe.py</code> y <code>barrido.py</code> → <code>datos/informe</code>', 'un CSV por corrida', '<code>informe/por-usuario-k10-s3.csv</code>', 'tu usuario'],
    ['6', 'curl → <code>api.py</code>', 'HTTP/1.1 en <code>127.0.0.1:8000</code>, JSON', '<code>GET /v1/items/1/comprados-juntos?k=5</code>', 'ninguno, y por eso escucha solo en <code>127.0.0.1</code>'],
    ['7', '<code>api.py</code> → <code>datos/</code>', 'lee dos Parquet una vez, en la primera request', '<code>coseno-s3.parquet</code> y <code>peliculas.parquet</code>', 'solo lectura'],
    ['8', '<code>api.py</code> → Redis', 'RESP sobre TCP a <code>127.0.0.1:56380</code>', '<code>GET cj:coseno-s3-…:1</code>', 'ninguno: sin contraseña y solo desde tu máquina'],
    ['9', '<code>fallas.py</code> → el paquete', '<code>import</code>', '<code>informe.informe(fuga=True)</code>', 'tu usuario'],
    ['10', '<code>tests/</code> → el paquete', '<code>import</code> en el mismo proceso', '<code>TestClient(api.app)</code> con una caché falsa', 'ninguno: no leen <code>datos/</code> ni tocan Redis'],
    ['11', '<code>publicar.py</code> → Redis', 'RESP en pipeline, lotes de 500 <code>SET</code>', '<code>SET cj:coseno-s3-…:1 "[…]"</code>', 'el mismo Redis sin contraseña'],
]))
add('<p>La frontera es tu máquina. Hay dos puertos abiertos, el 8000 de la API y el 56380 de Redis, y los dos escuchan solo en <code>127.0.0.1</code>: ni la API ni Redis piden credenciales. Redis usa el 56380 y no el 56379 de ML01, así que los dos proyectos pueden correr a la vez. Lo único que cruza la frontera es la descarga del laboratorio, hacia adentro, una vez.</p>\n')

add('<h3 id="excusa-viaje">El viaje, por adelantado</h3>\n')
add('<p>Las dos mitades de la guía: la de arriba calcula de noche, la de abajo sirve todo el día. La versión con cada salto, y qué pasa si Redis no contesta, está en <a href="#viaje">El viaje de un dato</a>.</p>\n')
add(figure(flow('fml02v0', 'Comprados juntos en ocho pasos',
                'Arriba, el cálculo: los positivos de entrenamiento forman la matriz M; MᵀM da la co-ocurrencia C; cada par se mide y se filtra por soporte; '
                'se quedan las 50 vecinas de cada película. Abajo, el servicio: se guardan en Parquet, se publican en Redis con una clave versionada, '
                'la API lee la clave y, si Redis no contesta, responde desde memoria.',
                [('Positivos', 'calificaciones de 4.0 o más'), ('M', 'usuarios × películas, CSR'), ('C = MᵀM', 'usuarios en común por par'),
                 ('Medir y filtrar', 'coseno, Jaccard o lift; soporte 3'), ('Top 50', 'por película, en Parquet'), ('Publicar', 'un SET por película'),
                 ('GET', 'cj:versión:película'), ('Si Redis cae', 'la misma lista, desde memoria')]),
              '<b>Figura ML02.2.</b> El cálculo y el servicio. Entre los dos solo viaja un Parquet.'))

# ---------------------------------------------------------------- antes de empezar
add('<h2 id="antes">Antes de empezar</h2>\n')
add('<h3 id="ae-repaso">Lo que viene de ML00 y ML01</h3>\n')
add('<p>Siete ideas de las dos guías anteriores vuelven aquí. Si las hiciste, la figura te dice dónde reaparece cada una; si no, cada fila de la tabla lleva a la sección que la explica. El <a href="#paso-laboratorio">paso 1</a> trae el laboratorio completo, así que esta guía funciona sola.</p>\n')
add(figure(cards('fml02r', 'Lo que vuelve de ML00 y ML01', 'Seis tarjetas: la partición por tiempo, la matriz de positivos, el recomendador como función, las métricas con intervalos, la línea base del conteo y una caché que se puede caer, cada una con lo que se vio y cómo vuelve en esta guía.', [
    ('Partición por tiempo', 'El pasado de cada usuario entrena y su último 10 % examina (ML00).', 'Las vecinas se calculan solo con el entrenamiento; con la prueba incluida, es la fuga.'),
    ('Matriz de positivos', 'Una fila por usuario, una columna por película, un 1 por cada 4.0 o más, en CSR (ML00).', 'Es la M de MᵀM: la co-ocurrencia sale de multiplicarla por sí misma.'),
    ('Recomendador como función', 'Recibe usuario, vistos y k, y devuelve una lista (ML00).', 'comprados.py devuelve una función con esa firma y el evaluador la mide igual.'),
    ('Métricas con intervalos', 'Recall, NDCG y cobertura, con el bootstrap y la diferencia pareada (ML01).', 'Cada medida lleva su NDCG contra el conteo, con su intervalo.'),
    ('La línea base', 'Contar positivos por película fue la vara más difícil de saltar (ML01).', 'Es la fila de referencia del informe y también el relleno de las listas.'),
    ('Una caché que se cae', 'Redis con timeout corto; la API sigue sin él (ML01).', 'Vuelve con claves por película y versión, publicadas antes de que lleguen las requests.'),
]), '<b>Figura ML02.R.</b> Lo que vuelve, y dónde.'))
add(table(['Idea', 'Dónde se explica', 'Dónde la usas aquí'], [
    ['La partición por tiempo', f'<a href="{ML0}#ae-particion">ML00, El pasado entrena y el futuro examina</a>', '<a href="#paso-informe">Paso 4</a>'],
    ['La matriz de positivos', f'<a href="{ML0}#ae-matriz">ML00, La matriz usuario-ítem</a>', '<a href="#paso-vecinos">Paso 2</a>'],
    ['El recomendador como función', f'<a href="{ML0}#paso-evaluar">ML00, El evaluador</a>', '<a href="#paso-recomendar">Paso 3</a>'],
    ['Las métricas', f'<a href="{ML0}#ae-metricas">ML00, Recall@k, NDCG@k y cobertura</a>', '<a href="#paso-informe">Paso 4</a>'],
    ['Los intervalos', f'<a href="{ML1}#ae-bootstrap">ML01, El bootstrap</a> y <a href="{ML1}#ae-pareada">la diferencia pareada</a>', '<a href="#paso-informe">Paso 4</a>'],
    ['La línea base', f'<a href="{ML1}#ae-popular">ML01, Cuatro maneras de contar lo popular</a>', '<a href="#paso-recomendar">Paso 3</a>'],
    ['La caché que se cae', f'<a href="{ML1}#ae-cache">ML01, Una caché que se puede caer</a>', '<a href="#paso-api">Paso 5</a>'],
]))

add('<h3 id="ae-instalar">Qué tienes que tener instalado</h3>\n')
add(table(['Herramienta', 'Para qué', 'Cómo comprobarlo'], [
    ['Git Bash, solo en Windows', 'Los comandos de la guía son de bash.', '<code>bash --version</code>'],
    ['uv', 'Instala Python 3.13 y las dependencias.', '<code>uv --version</code>'],
    ['Docker con Compose', 'Redis, en un contenedor.', '<code>docker compose version</code>'],
    ['curl', 'Pedirle vecinas a la API desde la terminal.', '<code>curl --version</code>'],
]))
add(f'<p>Cómo se instalan la terminal y uv está en <a href="{ML0}#ae-terminal">Antes de empezar de ML00</a>, y Docker en <a href="ia00-laboratorio.html#ae-docker">IA00</a>. Crea la carpeta del proyecto y entra:</p>\n')
add(code('bash', 'mkdir ml02-comprados-juntos\ncd ml02-comprados-juntos'))

add('<h3 id="ae-lamina">Los términos de la guía</h3>\n')
add(figure(plate('fml02l', 'Lámina ML02.A: los términos de comprados juntos',
                 'Doce términos en una rejilla: matriz de positivos, co-ocurrencia, conteo, coseno, Jaccard, lift, soporte mínimo, vecinas, semillas, relleno, clave versionada y publicar.',
                 [('Matriz de positivos', 'M: usuarios × películas'), ('Co-ocurrencia', 'C = MᵀM'), ('Conteo', 'juntos'),
                  ('Coseno', 'juntos / √(ni · nj)'), ('Jaccard', 'juntos / (ni + nj − juntos)'), ('Lift', 'juntos · U / (ni · nj)'),
                  ('Soporte mínimo', 'juntos ≥ 3'), ('Vecinas', 'las 50 mejores por película'), ('Semillas', 'los positivos del usuario'),
                  ('Relleno', 'el conteo de ML01'), ('Clave versionada', 'cj:versión:película'), ('Publicar', 'SET antes de servir')], 'gpu'),
              '<b>Lámina ML02.A.</b> Los doce términos, cada uno con su fórmula o su ejemplo. La clave de abajo dice dónde se explica cada uno.'))
add(plate_key([
    ('Matriz de positivos', 'M: una fila por usuario, una columna por película y un 1 donde la calificación es 4.0 o más.', 'ae-coocurrencia', 'La co-ocurrencia'),
    ('Co-ocurrencia', 'C = MᵀM: en (i, j), cuántos usuarios dieron positivo a las dos; en la diagonal, los positivos de cada una.', 'ae-coocurrencia', 'La co-ocurrencia'),
    ('Conteo', 'Los usuarios en común, tal cual. Premia a las películas muy vistas.', 'ae-medidas', 'Las medidas'),
    ('Coseno', 'El conteo dividido por la raíz del producto de los positivos de las dos.', 'ae-medidas', 'Las medidas'),
    ('Jaccard', 'Los usuarios en común sobre los que vieron alguna de las dos.', 'ae-medidas', 'Las medidas'),
    ('Lift', 'Cuántas veces más coinciden que si fueran independientes.', 'ae-medidas', 'Las medidas'),
    ('Soporte mínimo', 'Los pares con menos usuarios en común que el umbral no cuentan.', 'ae-soporte', 'El soporte'),
    ('Vecinas', 'Las 50 películas con más puntaje para cada película, guardadas en Parquet.', 'ae-topk', 'Las 50 vecinas'),
    ('Semillas', 'Las películas que le gustaron a un usuario en el entrenamiento: de ellas sale su lista.', 'ae-recomendar', 'De vecinas a una lista'),
    ('Relleno', 'Cuando las vecinas no alcanzan para k, la lista se completa con el conteo de ML01.', 'ae-recomendar', 'De vecinas a una lista'),
    ('Clave versionada', 'La clave de Redis lleva la medida, el soporte y la fecha de la tabla, y una tabla nueva no pisa la vieja.', 'ae-publicar', 'Publicar antes'),
    ('Publicar', 'Subir todas las listas a Redis antes de que lleguen las requests, en lugar de llenarla al vuelo.', 'ae-publicar', 'Publicar antes'),
]))

# ---------- ítem a ítem
add('<h3 id="ae-itemitem">Ítem a ítem: quien vio esta también vio</h3>\n')
add(analogy('Una librería de barrio sin computadora. El librero no sabe nada de ti, pero sabe que la mayoría de los que se llevaron un libro de cocina vasca también se llevaron uno de vinos. Cuando llevas el de cocina, te ofrece el de vinos. No te conoce a ti: conoce a los libros por la gente que se los lleva juntos.'))
add(f'<p>El filtrado colaborativo puede ir por usuarios («gente parecida a ti vio…») o por ítems («quien vio esta también vio…»). Esta guía va por ítems, como <a href="{M44}#item-item">M44</a>: los ítems cambian menos que las personas, la lista de una película sirve para cualquiera que esté en su página, y se puede calcular de antemano. Usa el mismo juguete de la figura 44.6: cuatro usuarios y cuatro películas.</p>\n')


def juguete():
    f = 'fml02j'
    b = []
    pels = ['A', 'B', 'C', 'D']
    vio = {('u1', 'A'), ('u2', 'A'), ('u4', 'A'), ('u1', 'B'), ('u2', 'B'), ('u3', 'B'), ('u2', 'C'), ('u3', 'C'), ('u4', 'D')}
    x0, y0, cw, ch = 120, 50, 70, 40
    for j, p in enumerate(pels):
        b.append(text(x0 + j * cw + cw / 2, y0 - 12, p, 'dg-label', 'middle'))
    for i, u in enumerate(['u1', 'u2', 'u3', 'u4']):
        y = y0 + i * ch
        b.append(text(x0 - 14, y + 25, u, 'dg-label', 'end'))
        for j, p in enumerate(pels):
            x = x0 + j * cw
            if (u, p) in vio:
                b.append(f'<rect class="dg-layer" style="--c: var(--l-gpu)" x="{x + 3}" y="{y + 3}" width="{cw - 6}" height="{ch - 6}" rx="6"/>')
                b.append(text(x + cw / 2, y + 25, '1', 'dg-label', 'middle'))
            else:
                b.append(f'<rect class="dg-box" x="{x + 3}" y="{y + 3}" width="{cw - 6}" height="{ch - 6}" rx="6"/>')
    b.append(text(x0 - 14, y0 + 4 * ch + 26, 'positivos', 'dg-small', 'end'))
    for j, n in enumerate([3, 3, 2, 1]):
        b.append(text(x0 + j * cw + cw / 2, y0 + 4 * ch + 26, str(n), 'dg-label', 'middle'))
    b.append(text(430, 60, 'Quien vio A también vio:', 'dg-group'))
    for k, (p, t) in enumerate([('B', 'con u1 y u2: dos personas'), ('C', 'con u2: una persona'), ('D', 'con u4: una persona')]):
        b.append(text(440, 92 + k * 30, f'{p}  {t}', 'dg-small'))
    b.append(text(430, 196, 'u1 dio un 2.0 a C: no es positivo,', 'dg-tiny'))
    b.append(text(430, 212, 'y por eso no cuenta.', 'dg-tiny'))
    return svg(f, 770, 260, 'El juguete: cuatro usuarios y cuatro películas',
               'Una rejilla de cuatro usuarios por cuatro películas. A la vieron u1, u2 y u4; B, u1, u2 y u3; C, u2 y u3; D, solo u4. '
               'Abajo, los positivos de cada película: 3, 3, 2 y 1. A la derecha, quien vio A también vio B con dos personas, y C y D con una cada una.', '\n'.join(b))


add(figure(juguete(), '<b>Figura ML02.3.</b> El juguete de M44, que es también el de las pruebas de esta guía. A = 10, B = 20, C = 30 y D = 40 en <code>tests/test_vecinos.py</code>.'))

# ---------- co-ocurrencia
add('<h3 id="ae-coocurrencia">La co-ocurrencia: C = MᵀM</h3>\n')
add(analogy('Una planilla de asistencia de un club con una fila por socio y una columna por actividad. Si pones la planilla de costado y la multiplicas por la original, cada casilla del resultado cuenta cuántos socios fueron a las dos actividades. Una cuenta, todas las parejas.'))
add(f'<p>M tiene una fila por usuario y una columna por película (la <dfn data-term="matriz-dispersa">matriz usuario-ítem</dfn> de <a href="{M43}#matriz">M43</a> y de ML00). Mᵀ la pone de costado: una fila por película. Al multiplicar, la celda (i, j) suma, usuario por usuario, el 1 de la película i por el 1 de la película j: solo suma cuando el usuario tiene las dos. Esa suma es el número de usuarios en común, y la diagonal (i, i) es cuántos positivos tiene la película i.</p>\n')


def coocurrencia():
    f = 'fml02c'
    b = []
    C = [[3, 2, 1, 1], [2, 3, 2, 0], [1, 2, 2, 0], [1, 0, 0, 1]]
    pels = ['A', 'B', 'C', 'D']
    x0, y0, cw = 200, 54, 56
    b.append(box(20, 70, 140, 50, 'M', '4 usuarios × 4 películas', 'gpu'))
    b.append(box(20, 150, 140, 50, 'Mᵀ', '4 películas × 4 usuarios', 'gpu'))
    b.append(edge(f, 'M162 135 H190'))
    b.append(text(90, 230, 'Mᵀ M = C', 'dg-label', 'middle'))
    for j, p in enumerate(pels):
        b.append(text(x0 + j * cw + cw / 2, y0 - 12, p, 'dg-label', 'middle'))
        b.append(text(x0 - 12, y0 + j * 40 + 25, p, 'dg-label', 'end'))
    for i in range(4):
        for j in range(4):
            x, y = x0 + j * cw, y0 + i * 40
            cls = 'dg-warnbox' if i == j else ('dg-box' if C[i][j] == 0 else None)
            if cls:
                b.append(f'<rect class="{cls}" x="{x + 3}" y="{y + 3}" width="{cw - 6}" height="34" rx="6"/>')
            else:
                b.append(f'<rect class="dg-layer" style="--c: var(--l-service)" x="{x + 3}" y="{y + 3}" width="{cw - 6}" height="34" rx="6"/>')
            b.append(text(x + cw / 2, y + 25, str(C[i][j]), 'dg-label', 'middle'))
    b.append(text(440, 64, 'En la diagonal: los positivos de cada película', 'dg-small'))
    b.append(text(440, 82, '(3, 3, 2 y 1). El código la guarda en n y la', 'dg-tiny'))
    b.append(text(440, 98, 'pone en cero: una película no es su vecina.', 'dg-tiny'))
    b.append(text(440, 134, 'Fuera de la diagonal: usuarios en común.', 'dg-small'))
    b.append(text(440, 152, 'C es simétrica: (A, B) = (B, A) = 2.', 'dg-tiny'))
    b.append(text(440, 168, 'B y D no tienen a nadie en común: 0, y', 'dg-tiny'))
    b.append(text(440, 184, 'eliminate_zeros() ni siquiera lo guarda.', 'dg-tiny'))
    return svg(f, 770, 250, 'La co-ocurrencia del juguete',
               'A la izquierda, M y su transpuesta. A la derecha, C = MᵀM, una matriz de cuatro por cuatro. La diagonal, resaltada, tiene los positivos '
               'de cada película: 3, 3, 2 y 1. Fuera de la diagonal: A con B 2, A con C 1, A con D 1, B con C 2, y ceros entre B y D y entre C y D.', '\n'.join(b))


add(figure(coocurrencia(), '<b>Figura ML02.4.</b> La co-ocurrencia del juguete. La prueba <code>test_la_coocurrencia_cuenta_usuarios_en_comun_y_no_tiene_diagonal</code> comprueba esta matriz, con la diagonal en cero.'))
add(f'<p>Con MovieLens small la multiplicación es dispersa de los dos lados: scipy solo recorre los positivos que existen. Lo que importa es el tamaño del resultado. MovieLens small trae 610 usuarios y 9 742 películas {DOC}; una C densa de float32 ocuparía 9 742 × 9 742 × 4 B = 379.6 MB, y casi toda sería ceros, porque la mayoría de los pares de películas no tienen a nadie en común. La C dispersa guarda solo los pares que sí: cuántos son lo imprime el <a href="#paso-vecinos">paso 2</a>.</p>\n')
add(figure(ficha('fml02f1', 'la co-ocurrencia', 'La matriz M de positivos del entrenamiento, en CSR.',
                 'Multiplica Mᵀ por M, guarda la diagonal aparte y la pone en cero.',
                 'C, dispersa y simétrica, y el vector n con los positivos de cada película.',
                 ['m, _, items = matriz.construir(train)', 'c, n = vecinos.coocurrencia(m)', '# juguete: n = [3, 3, 2, 1]', '# c[A, B] = 2, c[B, D] = 0 (no se guarda)'],
                 'Sin ella, contar los pares es un doble bucle sobre 9 742 películas, unos 47 millones de pares, casi todos sin nadie en común.',
                 'reco/vecinos.py, función coocurrencia; paso 2.'),
              '<b>Ficha ML02.F1.</b> La co-ocurrencia.'))

# ---------- medidas
add('<h3 id="ae-medidas">Cuatro medidas del mismo conteo</h3>\n')
add(analogy('Dos amigos que coinciden en tres fiestas no dicen lo mismo si uno va a una fiesta por año y el otro a doscientas. El que va a todas coincide con todo el mundo. Para saber si dos personas se buscan, hay que mirar cuántas veces coinciden comparado con cuántas veces sale cada una.'))
add(f'<p>Con <code>juntos</code> = C[i, j], n<sub>i</sub> y n<sub>j</sub> los positivos de cada película y U el número de usuarios, las cuatro medidas de <code>vecinos.medir</code> son:</p>\n')
add(table(['Medida', 'Fórmula', 'Qué pregunta responde', 'Qué premia'], [
    ['Conteo', 'juntos', '¿Cuántas personas tienen las dos?', 'Lo muy visto: una película que todos vieron es vecina de todas.'],
    [f'<dfn data-term="similitud-coseno">Coseno</dfn>', 'juntos / √(n<sub>i</sub> · n<sub>j</sub>)', '¿Cuánto se parecen sus columnas, sin importar el tamaño?', 'Un equilibrio: descuenta lo popular de las dos.'],
    [f'<dfn data-term="jaccard">Jaccard</dfn>', 'juntos / (n<sub>i</sub> + n<sub>j</sub> − juntos)', 'De los que vieron alguna, ¿qué fracción vio las dos?', 'Parejas de tamaño parecido.'],
    [f'<dfn data-term="lift">Lift</dfn>', 'juntos · U / (n<sub>i</sub> · n<sub>j</sub>)', '¿Cuántas veces más coinciden que por casualidad?', 'Lo raro: dos películas poco vistas que coinciden una vez.'],
]))
add(f'<p>El coseno y Jaccard están explicados en <a href="{M44}#item-item">M44</a>. El lift viene de las reglas de asociación (el análisis de canasta de los supermercados) y vuelve en M53. Su denominador es lo que se esperaría si ver una película no dijera nada de ver la otra: n<sub>i</sub>/U por n<sub>j</sub>/U, por U usuarios. Un lift de 1 es pura casualidad; de 4, cuatro veces más de lo esperado.</p>\n')


def medidas():
    f = 'fml02m'
    b = []
    datos = [('Conteo', [('B', 2, 2), ('C', 1, 1), ('D', 1, 1)], 2),
             ('Coseno', [('B', 0.667, '0.667'), ('D', 0.577, '0.577'), ('C', 0.408, '0.408')], 1),
             ('Jaccard', [('B', 0.5, '0.500'), ('D', 0.333, '0.333'), ('C', 0.25, '0.250')], 0.6),
             ('Lift', [('D', 1.333, '1.333'), ('B', 0.889, '0.889'), ('C', 0.667, '0.667')], 1.5)]
    w = 170
    for c, (nombre, filas, mx) in enumerate(datos):
        x = 20 + c * (w + 20)
        b.append(f'<rect class="dg-box" x="{x}" y="16" width="{w}" height="190" rx="8"/>')
        b.append(text(x + 12, 40, nombre, 'dg-group'))
        for k, (p, v, et) in enumerate(filas):
            y = 62 + k * 46
            bw = (w - 64) * v / mx
            b.append(text(x + 14, y + 18, p, 'dg-label'))
            b.append(f'<rect class="dg-layer" style="--c: var(--l-{"gpu" if k == 0 else "service"})" x="{x + 34}" y="{y + 2}" width="{bw:.1f}" height="22" rx="4"/>')
            b.append(text(x + 34, y + 40, str(et), 'dg-tiny dg-mono'))
    b.append(text(20, 232, 'Las vecinas de A, de la primera a la tercera. El conteo deja empatadas a C y D (el código desempata por id).', 'dg-tiny'))
    b.append(text(20, 248, 'Coseno y Jaccard ponen a D, que tiene un solo positivo, delante de C. El lift la pone primera, delante de B.', 'dg-tiny'))
    return svg(f, 770, 262, 'Las vecinas de A con cada medida',
               'Cuatro columnas, una por medida, con las tres vecinas de A ordenadas. Conteo: B 2, C 1, D 1. Coseno: B 0.667, D 0.577, C 0.408. '
               'Jaccard: B 0.500, D 0.333, C 0.250. Lift: D 1.333, B 0.889, C 0.667. El lift pone primera a D, la película con un solo positivo.', '\n'.join(b))


add(figure(medidas(), '<b>Figura ML02.5.</b> Las vecinas de A en el juguete, con U = 4. Las cuentas: coseno AD = 1 / √(3 · 1) = 0.577; Jaccard AB = 2 / (3 + 3 − 2) = 0.5; lift AD = 1 · 4 / (3 · 1) = 1.333.'))
add('<p>Cada medida se equivoca a su modo. El conteo recomienda siempre lo más visto, y eso ya lo hace la línea base de ML01. El lift premia a D porque D casi no se ve: con una sola persona detrás, cualquier coincidencia parece significativa. El coseno queda en el medio, y por eso es la medida por defecto de la API (<code>RECO_MEDIDA</code> en <code>config.py</code>). Cuál gana en las métricas no se adivina: lo dice el informe del <a href="#paso-informe">paso 4</a>.</p>\n')

# ---------- soporte
add('<h3 id="ae-soporte">El soporte mínimo</h3>\n')
add(analogy('Una encuesta con dos respuestas no dice nada, aunque las dos coincidan. Antes de creerle a un porcentaje, miras cuántas personas contestaron.'))
add(f'<p>El soporte de un par es su número de usuarios en común. Un par con soporte 1 descansa en una sola persona: su coincidencia puede ser una casualidad de una tarde. Con el lift el problema es grave, porque cuanto más raras son las dos películas, más grande es el número. <code>medir</code> descarta los pares con <code>juntos &lt; soporte</code> antes de calcular, y el soporte por defecto es 3 (<code>RECO_SOPORTE</code>) {REF}.</p>\n')
add(figure(compare('fml02s', 'Un par raro contra un par popular, con lift',
                   'A la izquierda, dos películas con un solo positivo cada una, del mismo usuario, con 610 usuarios: lift 610. A la derecha, dos películas con 300 positivos cada una y 200 usuarios en común: lift 1.36. El par raro gana por más de 400 veces con una sola persona detrás.',
                   ['Dos películas raras: n_i = 1, n_j = 1', 'Un mismo usuario les dio positivo: juntos = 1', 'lift = 1 · 610 / (1 · 1) = 610',
                    'Es el lift más alto posible: U.', 'Con soporte 3, el par no entra.'],
                   ['Dos películas populares: n_i = n_j = 300', 'Las comparten 200 usuarios: juntos = 200', 'lift = 200 · 610 / (300 · 300) = 1.36',
                    '610 / 1.36 = unas 450 veces menos.', 'Con soporte 3, entra sin problema.'],
                   'Soporte 1', 'Soporte 3'),
              '<b>Figura ML02.6.</b> El lift de un par raro y el de uno popular, con U = 610, los usuarios de MovieLens small. Los positivos del par popular son un ejemplo, no un dato del conjunto.'))
add('<p>El soporte tiene un precio: cada par que se descarta puede dejar a una película sin vecinas. Una película con dos positivos no puede tener ningún par con soporte 3. El <code>barrido</code> del paso 4 mide esa pérdida: para cada soporte, cuántas películas se quedan con vecinas y qué pasa con el NDCG. La falla <a href="#comprueba-fallas">«raras»</a> muestra los pares que suben sin él.</p>\n')

# ---------- top-k
add('<h3 id="ae-topk">Las 50 vecinas: guardar solo lo que se va a servir</h3>\n')
add(analogy('Un diccionario de sinónimos no lista todas las palabras del idioma junto a cada palabra, con un número de parecido: lista las cinco o seis que sirven. Lo demás ocuparía la biblioteca entera y nadie lo leería.'))
add(f'<p>La API devuelve como mucho 50 vecinas (<code>k</code> va de 1 a <code>VECINOS</code>), así que no tiene sentido guardar más. <code>top_k</code> ordena los pares por película, puntaje de mayor a menor y, para empatar, por id de la vecina, y se queda con las primeras 50 de cada película. El desempate por id importa: sin él, dos corridas con los mismos datos podrían devolver listas en otro orden, y la prueba no podría fijar el resultado.</p>\n')
add(figure(compare('fml02k', 'Lo que ocupa C densa contra las 50 vecinas',
                   'A la izquierda, la C densa de MovieLens small: 9 742 por 9 742 celdas de 4 bytes, 379.6 MB. A la derecha, la tabla de vecinas: como mucho 9 742 películas por 50 filas por 28 bytes, 13.6 MB, unas 28 veces menos, y casi siempre bastante menos, porque muchas películas no llegan a 50.',
                   ['C densa, float32', '9 742 × 9 742 celdas = 94 906 564', '× 4 B = 379.6 MB', 'Casi todo ceros.'],
                   ['Las 50 vecinas, como mucho', '9 742 × 50 filas = 487 100', '× 28 B (8 + 8 + 4 + 8) = 13.6 MB', 'movieId y vecino int64, juntos int32, puntaje float64.'],
                   'Todo', 'Lo que se sirve'),
              '<b>Figura ML02.7.</b> La cuenta del espacio. El paso 2 imprime la memoria real de la tabla, que es menor: muchas películas tienen menos de 50 vecinas con soporte 3.'))

# ---------- recomendar
add('<h3 id="ae-recomendar">De vecinas a una lista para una persona</h3>\n')
add(analogy('Le pides a un amigo que te recomiende algo y le dices tres películas que te gustaron. Él piensa qué va bien con cada una, y lo que aparece en las tres listas va primero.'))
add(f'<p>«Comprados juntos» se sirve en la página de una película, pero el laboratorio mide listas por usuario. Para medirlo, cada usuario recibe una lista armada con sus <b>semillas</b>, sus positivos del entrenamiento: para cada película candidata se suma su puntaje con cada semilla, y se ordena. Es el mismo recomendador ítem a ítem de <a href="{M44}#item-item">M44</a>. Lo que el usuario ya vio no entra. Y si las vecinas no alcanzan para llenar las k posiciones (un usuario sin positivos, o con semillas sin vecinas), la lista se completa con el conteo de ML01: el <b>relleno</b>. Sin relleno, la comparación con la línea base sería injusta en contra, porque algunas listas tendrían menos de k películas.</p>\n')
add(figure(flow('fml02rec', 'La lista de quien eligió A y C',
                'Un usuario con semillas A y C. Las vecinas de A son B 0.667, D 0.577 y C 0.408; las de C son B 0.816 y A 0.408. A y C ya las vio. Se suma: B 0.667 + 0.816 = 1.483; D 0.577. La lista es B, después D, y si se piden más, el relleno con lo popular.',
                [('Semillas', 'A y C, sus positivos'), ('Vecinas de A', 'B 0.667, D 0.577, C 0.408'), ('Vecinas de C', 'B 0.816, A 0.408'),
                 ('Sumar y sacar lo visto', 'B 1.483, D 0.577')], 'gpu',
                'Si k = 3, falta una: el relleno pone la más popular que el usuario no vio.'),
              '<b>Figura ML02.8.</b> Sumar vecinas. Son las cuentas de <code>test_suma_el_parecido_con_cada_semilla_y_no_repite_lo_visto</code>.'))

# ---------- publicar
add('<h3 id="ae-publicar">Publicar antes, con una clave versionada</h3>\n')
add(analogy('Una panadería no hornea el pan cuando entra el cliente: lo hornea de madrugada y lo pone en la vitrina. Y cuando cambia la receta, el pan nuevo va en una bandeja nueva con su etiqueta, sin mezclarse con el de ayer.'))
add(f'<p>En ML01 la lista popular se calculaba en la primera request y se guardaba en Redis con un TTL, el <dfn data-term="cache-aside">cache-aside</dfn> de <a href="{M04}#patrones">M04</a>. Aquí las listas ya están calculadas: no hay nada que calcular en la request, solo leer. Por eso <code>publicar</code> sube todas de una vez, en un pipeline de Redis, antes de servir. La API igual tiene un plan B: si una clave no está, lee de la tabla en memoria y la escribe.</p>\n')
add(f'<p>La clave es <code>cj:&lt;medida&gt;-s&lt;soporte&gt;-&lt;fecha del Parquet&gt;:&lt;película&gt;</code>. Cuando recalculas las vecinas, la fecha cambia y la versión también: las claves nuevas no pisan a las viejas, y una lista nunca mezcla dos cálculos. El precio es que las claves viejas se quedan en Redis hasta que alguien las borra, porque no llevan TTL; lo provoca la falla 4 de <a href="#comprueba-fallas">Las fallas</a>.</p>\n')
add(figure(compare('fml02p', 'Cache-aside contra publicar antes',
                   'A la izquierda, el cache-aside de ML01: la primera request calcula y guarda con TTL, las siguientes leen. A la derecha, esta guía: un comando sube todas las listas con una clave versionada; la API solo lee, y si una clave falta, la sirve desde memoria y la escribe.',
                   ['ML01: cache-aside con TTL', '1. Llega la request y Redis no tiene la clave.', '2. La API calcula la lista y la guarda 3 600 s.',
                    '3. Las siguientes leen de Redis hasta que vence.', 'Una lista para todos: una sola clave.'],
                   ['ML02: publicar antes', '1. reco publicar sube 1 SET por película.', '2. La API solo lee cj:versión:película.',
                    '3. Si falta, la sirve desde memoria y la escribe.', 'Una tabla nueva es otra versión: no pisa a la vieja.'],
                   'Calcular en la request', 'Calcular antes', bad_left=False),
              '<b>Figura ML02.9.</b> Las dos formas de llenar la caché. La de la derecha sirve cuando todo se puede calcular de antemano.'))
