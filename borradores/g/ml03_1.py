# ML03, parte 1: objetivos, la excusa con la arquitectura, el viaje corto y Antes de empezar.

add(objectives([
    'Entrenar ALS con confianza y BPR sobre los positivos de MovieLens con <code>implicit</code>, y guardar un vector por persona y otro por película.',
    'Elegir factores, regularización y alpha con una validación sacada del entrenamiento, sin mirar la prueba.',
    'Partir el puntaje de ALS en lo que aporta cada película que a alguien le gustó, y comprobar la cuenta contra <code>implicit</code>.',
    'Recomendarle a una persona que no estaba en el entrenamiento, sin reentrenar, con el fold-in de ALS.',
    'Reordenar una lista con MMR para que no repita lo mismo, y medir lo que eso cuesta en NDCG contra la línea base de ML01.',
]))

# ---------------------------------------------------------------- la excusa
add('<h2 id="excusa">La excusa</h2>\n')
add(f'<p>El inicio de la tienda dice «para ti». No es la página de una película, como en <a href="{ML2}">ML02</a>: es una lista para una persona, armada con todo lo que eligió antes. Comprados juntos podía hacerlo sumando vecinas, pero solo conoce los pares que alguien vio juntos. La <dfn data-term="factorizacion-matrices">factorización de matrices</dfn> de <a href="{M44}#factorizacion">M44</a> va por otro lado: aprende un vector corto por persona y otro por película, y el puntaje es el producto entre los dos. Dos películas que nadie vio juntas pueden quedar cerca si las eligió gente parecida.</p>\n')
add(f'<p>MovieLens tiene calificaciones, pero esta guía las usa como una tienda usa sus clics: un 1 donde hubo un positivo y nada en el resto, el <dfn data-term="feedback-implicito">feedback implícito</dfn> de <a href="{M44}#implicito">M44</a>. Con eso entrenas dos modelos de la librería <code>implicit</code>: <dfn data-term="als">ALS</dfn>, que le pone confianza a cada celda y resuelve por turnos, y <dfn data-term="bpr">BPR</dfn>, que aprende a poner lo elegido por encima de lo no elegido. Los dos se miden con el laboratorio de <a href="{ML0}">ML00</a> contra el conteo de <a href="{ML1}">ML01</a>, con intervalos.</p>\n')
add('<p>Al final, una API devuelve la lista de una persona conocida y también la de alguien que llega con tres películas y ninguna historia, sin reentrenar. Todo corre en memoria: los factores de MovieLens small ocupan unos pocos megabytes, y no hace falta Redis.</p>\n')


def arch():
    f = 'fml031'
    b = []
    b.append('<rect class="dg-frame" x="8" y="8" width="596" height="484" rx="8"/>')
    b.append(text(20, 482, 'tu máquina', 'dg-group'))
    b.append(box(24, 50, 140, 46, 'tu terminal', 'uv run reco …', 'client', 'terminal'))
    b.append('<g data-part="fallas"><rect class="dg-warnbox" x="24" y="190" width="140" height="44" rx="6"/>'
             + text(94, 209, 'fallas.py', 'dg-label', 'middle') + text(94, 224, 'sobreajuste, prueba', 'dg-tiny', 'middle') + '</g>')
    b.append('<g data-part="tests"><rect class="dg-box" x="24" y="262" width="140" height="44" rx="6"/>'
             + text(94, 281, 'tests/', 'dg-label', 'middle') + text(94, 296, 'pytest, juguetes', 'dg-tiny', 'middle') + '</g>')
    b.append(box(24, 399, 140, 46, 'curl', 'HTTP :8000', 'client', 'curl'))
    b.append('<rect class="dg-frame" x="184" y="32" width="206" height="290" rx="8"/>')
    b.append(text(196, 48, 'proceso de Python (uv run reco)', 'dg-group'))
    items = [('cli', 58, 'cli.py', 'comandos', 'service'), ('config', 90, 'config.py', 'rutas y perillas', None),
             ('laboratorio', 122, 'laboratorio', 'de ML00 y ML01', 'service'), ('factores', 154, 'factores.py', 'ALS y BPR', 'gpu'),
             ('busqueda', 186, 'busqueda.py', 'la rejilla', 'service'), ('informe', 218, 'informe.py', 'contra el conteo', 'service'),
             ('explicar', 250, 'explicar.py', 'aportes, fold-in', 'gpu'), ('diversidad', 282, 'diversidad.py', 'MMR', 'gpu')]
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
          ('particion', 122, 'particion/', 'train y test'), ('dmodelos', 154, 'modelos/', '.npz y elegidos'),
          ('dinforme', 186, 'informe/', 'CSV')]
    for part, y, lab, sub in ds:
        b.append(f'<g data-part="{part}"><rect class="dg-layer" x="422" y="{y}" width="156" height="26" rx="6" style="--c: var(--l-db)"/>'
                 + text(430, y + 17, lab, 'dg-small') + text(570, y + 17, sub, 'dg-tiny', 'end') + '</g>')
    b.append('<rect class="dg-box" x="422" y="400" width="156" height="46" rx="8"/>')
    b.append(text(500, 419, 'en memoria de la API', 'dg-small', 'middle'))
    b.append(text(500, 435, 'U, V y VᵀV', 'dg-tiny dg-mono', 'middle'))
    b.append(box(626, 60, 130, 46, 'GroupLens', 'HTTPS, una vez', 'external', 'grouplens'))
    b.append(edge(f, 'M164 72 H194'))
    b.append(edge(f, 'M382 132 H398 V20 H690 V58'))
    b.append(edge(f, 'M382 135 H420'))
    b.append(edge(f, 'M382 167 H420'))
    b.append(edge(f, 'M382 199 H420'))
    b.append(f'<path class="dg-edge" d="M382 231 H400 V199"/>')
    b.append(edge(f, 'M164 422 H194'))
    b.append(edge(f, 'M382 412 H396 V250 H500 V234'))
    b.append(edge(f, 'M164 212 H182'))
    b.append(edge(f, 'M164 284 H182'))
    b.append(edge(f, 'M382 434 H420', dashed=True))
    for n, x, y in [(1, 178, 58), (2, 540, 20), (3, 401, 120), (4, 401, 155), (5, 412, 214), (6, 178, 408),
                    (7, 470, 262), (8, 174, 198), (9, 174, 270), (10, 401, 448)]:
        b.append(pin(n, x, y))
    desc = ('Todo corre en tu máquina. A la izquierda, tu terminal, fallas.py, las pruebas y curl. En el centro, un proceso de Python, '
            'uv run reco, con cli, config, el laboratorio de ML00 y ML01, factores, busqueda, informe, explicar y diversidad; debajo, otro proceso, '
            'reco servir, con api.py. A la derecha, la carpeta datos con crudo, parquet, particion, modelos e informe, y la memoria de la API con U, V y VᵀV. '
            'Fuera, GroupLens. Diez flechas numeradas: el comando, la descarga, el laboratorio que escribe, factores que guarda su .npz, busqueda e informe '
            'que escriben sus CSV, curl que pide a la API, la API que lee los datos, fallas.py, las pruebas y la API que guarda los factores en memoria.')
    return svg(f, 770, 500, 'Para ti: qué corre dónde y qué viaja por cada flecha', desc, '\n'.join(b))


add(figure(arch(), '<b>Figura ML03.1.</b> Todo lo que vas a armar. <code>uv run reco entrenar</code> entrena y termina; '
           '<code>uv run reco servir</code> queda escuchando. Lo único que sale a Internet es la descarga del laboratorio, una vez.', arch=True))
add('<p>Cada flecha numerada es una conversación entre dos piezas:</p>\n')
add(table(['#', 'De → a', 'Protocolo y formato', 'Ejemplo', 'Con qué permiso'], [
    ['1', 'terminal → <code>cli.py</code>', 'un proceso nuevo; los argumentos llegan como texto', '<code>uv run reco entrenar --modelo als</code>', 'tu usuario del sistema'],
    ['2', 'el laboratorio → GroupLens', 'HTTPS al 443, <code>GET</code> de dos archivos', '<code>ml-latest-small.zip</code> y su <code>.md5</code>', 'ninguno: son públicos'],
    ['3', 'el laboratorio → <code>datos/</code>', 'archivos: zip, CSV y Parquet', '<code>particion/por-usuario/train.parquet</code>', 'tu usuario, dentro del proyecto'],
    ['4', '<code>factores.py</code> → <code>datos/modelos</code>', 'un <code>.npz</code> de numpy por modo y modelo', '<code>modelos/por-usuario/als.npz</code>', 'tu usuario'],
    ['5', '<code>busqueda.py</code> e <code>informe.py</code> → <code>datos/informe</code>', 'un CSV por corrida; la búsqueda deja además un JSON en <code>modelos/</code>', '<code>informe/busqueda-als-por-usuario.csv</code>', 'tu usuario'],
    ['6', 'curl → <code>api.py</code>', 'HTTP/1.1 en <code>127.0.0.1:8000</code>, JSON', '<code>GET /v1/usuarios/1/para-ti?k=5</code>', 'ninguno, y por eso escucha solo en <code>127.0.0.1</code>'],
    ['7', '<code>api.py</code> → <code>datos/</code>', 'lee el <code>.npz</code>, la partición y los títulos una vez, en la primera request', '<code>als.npz</code> y <code>peliculas.parquet</code>', 'solo lectura'],
    ['8', '<code>fallas.py</code> → el paquete', '<code>import</code>', '<code>busqueda.buscar(sobre_prueba=True)</code>', 'tu usuario'],
    ['9', '<code>tests/</code> → el paquete', '<code>import</code> en el mismo proceso', '<code>TestClient(api.app)</code> con datos de juguete', 'ninguno: no leen <code>datos/</code>'],
    ['10', '<code>api.py</code> → su memoria', 'arreglos de numpy, una vez', 'U, V y VᵀV, para no recalcularlos por request', 'el proceso de la API'],
]))
add('<p>La frontera es tu máquina. Hay un solo puerto abierto, el 8000 de la API, y escucha solo en <code>127.0.0.1</code>: la API no pide credenciales. Lo único que cruza la frontera es la descarga del laboratorio, hacia adentro, una vez. A diferencia de ML01 y ML02, no hay Redis: el puntaje de una persona es una multiplicación de una matriz por un vector, y se calcula en cada request.</p>\n')

add('<h3 id="excusa-viaje">El viaje, por adelantado</h3>\n')
add('<p>Las dos mitades de la guía: la de arriba entrena, la de abajo sirve. La versión con cada salto, y qué pasa con alguien que no estaba en el entrenamiento, está en <a href="#viaje">El viaje de un dato</a>.</p>\n')
add(figure(flow('fml03v0', 'Para ti en ocho pasos',
                'Arriba, el entrenamiento: los positivos forman la matriz M; se elige con validación; ALS o BPR aprenden U y V; se guardan en un npz. '
                'Abajo, el servicio: la API carga los factores, multiplica V por el vector de la persona, saca lo visto y corta en k; '
                'si la persona no tiene vector, lo calcula con el fold-in o responde con lo popular.',
                [('Positivos', 'calificaciones de 4.0 o más'), ('Validar', 'la rejilla, sin la prueba'), ('Entrenar', 'ALS o BPR: U y V'),
                 ('Guardar', 'als.npz con sus perillas'), ('Cargar', 'U, V y VᵀV en memoria'), ('Puntuar', 'V · u: una por película'),
                 ('Elegir', 'sin lo visto; MMR opcional'), ('Sin vector', 'fold-in o lo popular')]),
              '<b>Figura ML03.2.</b> El entrenamiento y el servicio. Entre los dos solo viaja un archivo <code>.npz</code>.'))

# ---------------------------------------------------------------- antes de empezar
add('<h2 id="antes">Antes de empezar</h2>\n')
add('<h3 id="ae-repaso">Lo que viene de ML00, ML01 y ML02</h3>\n')
add('<p>Seis ideas de las guías anteriores vuelven aquí. Si las hiciste, la figura te dice dónde reaparece cada una; si no, cada fila de la tabla lleva a la sección que la explica. El <a href="#paso-laboratorio">paso 1</a> trae el laboratorio completo, así que esta guía funciona sola.</p>\n')
add(figure(cards('fml03r', 'Lo que vuelve de ML00, ML01 y ML02', 'Seis tarjetas: la partición por tiempo, la matriz de positivos, el recomendador como función, las métricas con intervalos, la línea base del conteo y comprados juntos, cada una con lo que se vio y cómo vuelve en esta guía.', [
    ('Partición por tiempo', 'El pasado de cada usuario entrena y su último 10 % examina (ML00).', 'Se parte otra vez, adentro del entrenamiento, para elegir perillas sin mirar la prueba.'),
    ('Matriz de positivos', 'Una fila por usuario, una columna por película, un 1 por cada 4.0 o más, en CSR (ML00).', 'Es lo que entra a implicit; ALS la convierte en confianza.'),
    ('Recomendador como función', 'Recibe usuario, vistos y k, y devuelve una lista (ML00).', 'factores.recomendador devuelve una con esa firma, y el evaluador la mide igual.'),
    ('Métricas con intervalos', 'Recall, NDCG y cobertura, con el bootstrap y la diferencia pareada (ML01).', 'Cada modelo lleva su NDCG contra el conteo, con su intervalo, y una columna nueva: diversidad.'),
    ('La línea base', 'Contar positivos por película fue la vara más difícil de saltar (ML01).', 'Es la fila de referencia, el relleno de las listas y la respuesta para quien no tiene vector.'),
    ('Comprados juntos', 'Vecinas por pares de películas que la gente vio juntas (ML02).', 'Su fila del informe sirve para comparar: contar pares contra aprender vectores.'),
]), '<b>Figura ML03.R.</b> Lo que vuelve, y dónde.'))
add(table(['Idea', 'Dónde se explica', 'Dónde la usas aquí'], [
    ['La partición por tiempo', f'<a href="{ML0}#ae-particion">ML00, El pasado entrena y el futuro examina</a>', '<a href="#paso-buscar">Paso 3</a>'],
    ['La matriz de positivos', f'<a href="{ML0}#ae-matriz">ML00, La matriz usuario-ítem</a>', '<a href="#paso-entrenar">Paso 2</a>'],
    ['El recomendador como función', f'<a href="{ML0}#paso-evaluar">ML00, El evaluador</a>', '<a href="#paso-entrenar">Paso 2</a>'],
    ['Las métricas', f'<a href="{ML0}#ae-metricas">ML00, Recall@k, NDCG@k y cobertura</a>', '<a href="#paso-informe">Paso 4</a>'],
    ['Los intervalos', f'<a href="{ML1}#ae-bootstrap">ML01, El bootstrap</a> y <a href="{ML1}#ae-pareada">la diferencia pareada</a>', '<a href="#paso-informe">Paso 4</a>'],
    ['La línea base', f'<a href="{ML1}#ae-popular">ML01, Cuatro maneras de contar lo popular</a>', '<a href="#paso-informe">Paso 4</a>'],
    ['Comprados juntos', f'<a href="{ML2}#ae-itemitem">ML02, Ítem a ítem</a>', '<a href="#comprueba-informe">El informe</a>'],
]))

add('<h3 id="ae-instalar">Qué tienes que tener instalado</h3>\n')
add(table(['Herramienta', 'Para qué', 'Cómo comprobarlo'], [
    ['Git Bash, solo en Windows', 'Los comandos de la guía son de bash.', '<code>bash --version</code>'],
    ['uv', 'Instala Python 3.13 y las dependencias.', '<code>uv --version</code>'],
    ['curl', 'Pedirle listas a la API desde la terminal.', '<code>curl --version</code>'],
]))
add(f'<p>Cómo se instalan la terminal y uv está en <a href="{ML0}#ae-terminal">Antes de empezar de ML00</a>. Esta guía no usa Docker. Crea la carpeta del proyecto y entra:</p>\n')
add(code('bash', 'mkdir ml03-para-ti\ncd ml03-para-ti'))
add(callout('fail', 'Si implicit no se instala', '<p><code>implicit</code> trae partes compiladas. Para Python 3.13 en Linux, macOS y Windows de 64 bits hay ruedas listas en PyPI, y <code>uv sync</code> no compila nada. Si ves que intenta compilar (<code>Building implicit==0.7.3</code> y un error de CMake o de un compilador de C++), tu plataforma no tiene rueda: revisa que <code>uv run python -c "import platform; print(platform.machine())"</code> diga <code>x86_64</code>, <code>AMD64</code> o <code>arm64</code>, y que la versión de Python sea la 3.13.</p>'))

add('<h3 id="ae-lamina">Los términos de la guía</h3>\n')
add(figure(plate('fml03l', 'Lámina ML03.A: los términos de para ti',
                 'Doce términos en una rejilla: factores, puntaje, preferencia, confianza, ALS, BPR, regularización, validación, aporte, fold-in, MMR y diversidad de géneros.',
                 [('Factores', 'U: personas, V: películas'), ('Puntaje', 'u · v'), ('Preferencia', 'p = 1 si hubo positivo'),
                  ('Confianza', 'c = 1 + α · r'), ('ALS', 'fija uno, resuelve el otro'), ('BPR', 'vista > no vista'),
                  ('Regularización', 'λ · |u|²'), ('Validación', 'la prueba de adentro'), ('Aporte', 'c · vⱼᵀ A⁻¹ vᵢ'),
                  ('Fold-in', 'x = A⁻¹ b, sin reentrenar'), ('MMR', 'relevancia − parecido'), ('Diversidad', '1 − Jaccard de géneros')], 'gpu'),
              '<b>Lámina ML03.A.</b> Los doce términos, cada uno con su fórmula o su ejemplo. La clave de abajo dice dónde se explica cada uno.'))
add(plate_key([
    ('Factores', 'Un vector corto por persona (las filas de U) y otro por película (las filas de V), aprendidos de la matriz.', 'ae-factores', 'Un vector por persona'),
    ('Puntaje', 'El producto entre el vector de una persona y el de una película: cuánto le gustaría, en la escala del modelo.', 'ae-factores', 'Un vector por persona'),
    ('Preferencia', 'Un 1 donde hubo un positivo y un 0 en todo lo demás: lo que el modelo intenta reproducir.', 'ae-confianza', 'La confianza'),
    ('Confianza', 'Cuánto creerle a cada celda: 1 + α en un positivo, 1 en un hueco.', 'ae-confianza', 'La confianza'),
    ('ALS', 'Fija los vectores de las películas y resuelve los de las personas con una fórmula cerrada; después al revés.', 'ae-als', 'ALS por turnos'),
    ('BPR', 'Aprende con pares: que una película elegida quede por encima de una no elegida, para la misma persona.', 'ae-bpr', 'BPR'),
    ('Regularización', 'Un castigo a los vectores largos que evita que el modelo se aprenda de memoria los pocos positivos de cada uno.', 'ae-validacion', 'Las perillas'),
    ('Validación', 'Lo último de cada persona dentro del entrenamiento, usado para elegir las perillas. La prueba no se toca.', 'ae-validacion', 'Las perillas'),
    ('Aporte', 'Cuánto suma al puntaje de una película cada película que a la persona le gustó.', 'ae-explicar', 'Por qué esta película'),
    ('Fold-in', 'Calcular el vector de alguien nuevo con la misma fórmula de ALS, con V fija, sin reentrenar.', 'ae-foldin', 'Alguien nuevo'),
    ('MMR', 'Elegir de a una la película con más relevancia y menos parecido a las ya elegidas.', 'ae-diversidad', 'Diversidad'),
    ('Diversidad', 'Qué tan distintos son los géneros de una lista: 0 si todas tienen los mismos.', 'ae-diversidad', 'Diversidad'),
]))

# ---------- factores
add('<h3 id="ae-factores">Un vector por persona y otro por película</h3>\n')
add(analogy('Una radio con dos perillas: graves y agudos. Cada canción tiene su mezcla, y cada oyente tiene la suya. Si conoces las perillas de los dos, adivinas si le va a gustar sin que la haya escuchado: una persona de graves con una canción de graves. La factorización aprende esas perillas solas, sin que nadie les ponga nombre, y en lugar de dos usa 64.'))
add(f'<p>Comprados juntos guardaba, para cada película, una lista de vecinas. La factorización guarda menos y sabe más: una matriz U con un vector de k números por persona, y una V con uno por película. El puntaje de una persona para una película es el producto escalar de los dos vectores, y la lista son las películas de puntaje más alto que no vio. La teoría, con la pérdida y el sobreajuste, está en <a href="{M44}#factorizacion">M44</a>. Aquí la ves con el juguete de las pruebas: dos personas, cuatro películas y vectores de dos números.</p>\n')


def juguete():
    f = 'fml03j'
    b = []
    b.append(text(20, 30, 'U: un vector por persona', 'dg-group'))
    for i, (u, v) in enumerate([('persona 1', '[1, 0]'), ('persona 2', '[0, 1]')]):
        y = 44 + i * 44
        b.append(f'<rect class="dg-layer" style="--c: var(--l-client)" x="20" y="{y}" width="160" height="34" rx="6"/>')
        b.append(text(32, y + 22, u, 'dg-small'))
        b.append(text(168, y + 22, v, 'dg-small dg-mono', 'end'))
    b.append(text(210, 30, 'V: un vector por película', 'dg-group'))
    for i, (m, v) in enumerate([('10 · A', '[1, 0]'), ('20 · B', '[0.9, 0.1]'), ('30 · C', '[0, 1]'), ('40 · D', '[0.5, 0.5]')]):
        y = 44 + i * 40
        b.append(f'<rect class="dg-layer" style="--c: var(--l-gpu)" x="210" y="{y}" width="170" height="30" rx="6"/>')
        b.append(text(222, y + 20, m, 'dg-small'))
        b.append(text(368, y + 20, v, 'dg-small dg-mono', 'end'))
    b.append(text(420, 30, 'puntaje = u · v', 'dg-group'))
    pels = ['A', 'B', 'C', 'D']
    vals = [[1, 0.9, 0, 0.5], [0, 0.1, 1, 0.5]]
    vista = {(0, 0), (1, 2)}
    for j, p in enumerate(pels):
        b.append(text(470 + j * 56 + 25, 52, p, 'dg-label', 'middle'))
    for i in range(2):
        y = 62 + i * 46
        b.append(text(456, y + 24, f'p{i + 1}', 'dg-label', 'end'))
        for j in range(4):
            x = 470 + j * 56
            cls = 'dg-warnbox' if (i, j) in vista else 'dg-box'
            b.append(f'<rect class="{cls}" x="{x}" y="{y}" width="50" height="38" rx="6"/>')
            b.append(text(x + 25, y + 18, f'{vals[i][j]:g}', 'dg-small', 'middle'))
            if (i, j) in vista:
                b.append(text(x + 25, y + 32, 'vista', 'dg-tiny', 'middle'))
    b.append(text(700, 86, 'B, D', 'dg-label'))
    b.append(text(700, 132, 'D, B', 'dg-label'))
    b.append(text(700, 52, 'k = 2', 'dg-group'))
    b.append(text(420, 190, 'La persona 1 vio A. B apunta casi al mismo lado que A, y queda primera;', 'dg-tiny'))
    b.append(text(420, 206, 'D está entre los dos gustos y queda segunda. C no le suma nada.', 'dg-tiny'))
    b.append(text(20, 230, 'Los números de verdad no son tan limpios: son 64 por vector, y ninguno tiene nombre.', 'dg-tiny'))
    return svg(f, 770, 250, 'El juguete: dos personas, cuatro películas, vectores de dos números',
               'A la izquierda, U con el vector de la persona 1, uno cero, y el de la persona 2, cero uno. En el centro, V con cuatro películas: '
               'A uno cero, B 0.9 y 0.1, C cero uno, D 0.5 y 0.5. A la derecha, la tabla de puntajes: la persona 1 da 1, 0.9, 0 y 0.5; '
               'la persona 2, 0, 0.1, 1 y 0.5. La persona 1 vio A y la 2 vio C. Las listas de dos son B y D para la 1, y D y B para la 2.', '\n'.join(b))


add(figure(juguete(), '<b>Figura ML03.3.</b> El juguete de <code>tests/test_factores.py</code> y <code>tests/test_api.py</code>. Las cuentas se hacen con lápiz: el puntaje de la persona 1 con B es 1 · 0.9 + 0 · 0.1 = 0.9.'))
add(figure(ficha('fml03f1', 'los factores', 'La matriz de positivos del entrenamiento, una perilla k y las de cada algoritmo.',
                 'Aprende un vector de k números por persona y por película, para que el producto se parezca a los positivos.',
                 'U, de usuarios × k, y V, de películas × k, con el id de cada fila, en un .npz.',
                 ['puntajes = V @ U[fila de la persona 1]      ->  [1.0, 0.9, 0.0, 0.5]',
                  'sin lo visto (A), los dos mejores          ->  B (0.9), D (0.5)',
                  'MovieLens small, k = 64, float32           ->  U de 610 × 64 y V de ~9 000 × 64'],
                 'Cada lista sale de contar algo (lo popular, los pares). Dos películas que nadie vio juntas no tienen nada que ver, aunque las elija la misma clase de gente.',
                 'reco/factores.py, paso 2: entrenar, Factores, top_k y recomendador. Se usan en el informe, la búsqueda y la API.'),
              '<b>Ficha ML03.F1.</b> Los factores, en una ficha. El tamaño de V depende de cuántas películas quedan en el entrenamiento; lo imprime <code>reco entrenar</code>.'))

# ---------- confianza
add('<h3 id="ae-confianza">La confianza: un hueco no es un «no me gusta»</h3>\n')
add(analogy('Un mozo anota qué platos pide cada cliente. Un plato que pediste es una señal fuerte. Uno que nunca pediste dice poco: quizás no te gusta, o quizás nunca lo viste en la carta. El mozo no los ignora, pero les cree menos.'))
add(f'<p>Con feedback implícito, la matriz tiene unos y huecos. Si el modelo solo mirara los unos, aprendería a decir «1» a todo. Si tratara los huecos como ceros firmes, creería que nadie quiere lo que no vio. ALS hace lo de <a href="{M44}#implicito">M44</a>: la <b>preferencia</b> es 1 en un positivo y 0 en un hueco, y la <b>confianza</b> dice cuánto creerle. En esta guía cada positivo vale 1, así que la confianza es 1 + α en un positivo y 1 en un hueco. Con α = 10, el modelo se esfuerza 11 veces más en acertar un positivo que un hueco.</p>\n')


def conf():
    f = 'fml03c'
    b = []
    pels = ['A', 'B', 'C', 'D', 'E', 'F']
    r = [1, 0, 1, 0, 0, 1]
    x0, cw = 230, 76
    for j, p in enumerate(pels):
        b.append(text(x0 + j * cw + 33, 30, p, 'dg-label', 'middle'))
    filas = [('positivo r (4.0 o más)', r, None), ('preferencia p', r, None), ('confianza c = 1 + 10 · r', [11 if v else 1 for v in r], 'gpu')]
    for i, (lab, vals, layer) in enumerate(filas):
        y = 42 + i * 46
        b.append(text(214, y + 24, lab, 'dg-small', 'end'))
        for j, v in enumerate(vals):
            x = x0 + j * cw
            if r[j]:
                b.append(f'<rect class="dg-layer" style="--c: var(--l-{layer or "service"})" x="{x}" y="{y}" width="66" height="36" rx="6"/>')
            else:
                b.append(f'<rect class="dg-box" x="{x}" y="{y}" width="66" height="36" rx="6"/>')
            b.append(text(x + 33, y + 23, str(v) if (v or i) else '·', 'dg-label', 'middle'))
    b.append(text(230, 200, 'Los huecos entran al entrenamiento con p = 0 y c = 1: no se ignoran, se les cree poco.', 'dg-tiny'))
    b.append(text(230, 216, 'La rejilla prueba α = 1, 10 y 40: la confianza de un positivo es 2, 11 o 41.', 'dg-tiny'))
    return svg(f, 770, 232, 'Una fila de la matriz: positivo, preferencia y confianza',
               'Seis películas, de A a F. La persona dio positivo a A, C y F. La fila de positivos es 1, vacío, 1, vacío, vacío, 1. La preferencia es 1, 0, 1, 0, 0, 1. '
               'La confianza, con alfa 10, es 11, 1, 11, 1, 1, 11.', '\n'.join(b))


add(figure(conf(), '<b>Figura ML03.4.</b> Una fila de la matriz de ML00 convertida en preferencia y confianza. <code>factores.confianza</code> solo toca las celdas guardadas; los unos de los huecos los supone <code>implicit</code> sin guardarlos.'))
add(callout('def', 'Lo que hace implicit con la matriz', f'<p>El constructor de <code>AlternatingLeastSquares</code> tiene un parámetro <code>alpha</code>, y en la versión 0.7.3 lo multiplica por cada valor de la matriz para obtener la confianza. Esta guía arma la confianza a mano, con <code>factores.confianza</code>, y le pasa <code>alpha=1.0</code>: así el número que entra es el mismo que usan <code>explicar.py</code> y el fold-in, y una prueba compara las dos cuentas {DOC}.</p>'))

# ---------- ALS
add('<h3 id="ae-als">ALS: por turnos, con una fórmula cerrada</h3>\n')
add(analogy('Dos personas acomodan una sala. Una mueve los sillones con la mesa quieta; después la otra mueve la mesa con los sillones quietos. Mover las dos cosas a la vez es un lío; mover una con la otra fija tiene una sola mejor respuesta.'))
add(f'<p>Si V está fija, el mejor vector de cada persona sale de resolver un sistema de k × k ecuaciones, sin descenso por gradiente: es mínimos cuadrados con pesos. Después, con U fija, lo mismo para cada película. Cada vuelta baja el error, y quince vueltas alcanzan para MovieLens small. La figura escribe la ecuación de una persona; es la que vas a usar dos veces más, para explicar un puntaje y para el fold-in.</p>\n')
add(figure(flow('fml03a', 'ALS por turnos',
                'Cinco pasos: la matriz de confianza; con V fija se resuelve cada fila de U; con U fija se resuelve cada fila de V; se repite quince veces; se guardan U y V.',
                [('C = 1 + α · r', 'la confianza, a mano'), ('V fija', 'resuelve cada persona'), ('U fija', 'resuelve cada película'),
                 ('15 vueltas', 'iteraciones de config.py'), ('U y V', 'al .npz, con sus perillas')], 'gpu',
                note='Cada persona: (VᵀV + λI + Σ (c − 1) v vᵀ) x = Σ c v, con las sumas sobre las películas que eligió.'),
              f'<b>Figura ML03.5.</b> ALS en cinco cajas. VᵀV es igual para todas las personas y se calcula una vez por vuelta: por eso los huecos no cuestan, aunque sean el 98&#8239;% de la matriz. Más detalle en <a href="{M44}#implicito">M44</a>.'))
add(pydef('<code>VᵀV</code> en numpy es <code>V.T @ V</code>: <code>.T</code> es la transpuesta y <code>@</code> la multiplicación de matrices. <code>np.linalg.solve(A, b)</code> resuelve el sistema A x = b sin calcular la inversa, que es más lento y menos exacto.'))

# ---------- BPR
add('<h3 id="ae-bpr">BPR: aprender el orden, no el número</h3>\n')
add(analogy('Un catador que no puntúa vinos del 1 al 10: le das dos copas y dice cuál prefiere. Con suficientes pares, sabes ordenar toda la bodega, aunque nunca hayas tenido un número.'))
add(f'<p>Una lista solo necesita el orden. <a href="{M44}#bpr">BPR</a> lo aprende directo: toma una persona, una película que eligió y otra que no, y empuja los vectores para que la elegida quede arriba. Lo hace con descenso por gradiente, muestreando pares, cien pasadas. No tiene la ecuación cerrada de ALS, y eso tiene un costo concreto en esta guía: no sirve para el fold-in ni para partir un puntaje en aportes.</p>\n')
add(figure(compare('fml03b', 'ALS contra BPR',
                   'Dos columnas. ALS mira todas las celdas con confianza, minimiza un error cuadrático, resuelve un sistema por fila, tiene fórmula cerrada para alguien nuevo y para explicar, y sus perillas son factores, regularización y alpha. '
                   'BPR mira pares de vista contra no vista, maximiza que la vista quede arriba, usa descenso por gradiente con cien pasadas, no tiene fórmula cerrada, y sus perillas son factores, tasa y regularización.',
                   ['Mira todas las celdas, con confianza.', 'Minimiza un error cuadrático.', 'Resuelve un sistema de k × k por fila.',
                    'Fórmula cerrada: fold-in y aportes.', 'Perillas: factores, λ y α.'],
                   ['Mira pares: (elegida, no elegida).', 'Maximiza que la elegida quede arriba.', 'Descenso por gradiente, 100 pasadas.',
                    'Sin fórmula cerrada para alguien nuevo.', 'Perillas: factores, tasa y λ.'], 'ALS', 'BPR', bad_left=False),
              '<b>Figura ML03.6.</b> Los dos algoritmos que vas a comparar. Cuál ordena mejor MovieLens no se sabe de antemano: lo dice el informe del paso 4.'))
add(callout('def', 'Un detalle de implicit', f'<p>En <code>implicit</code> 0.7.3, los vectores de BPR tienen una columna más que los factores pedidos: la última es el sesgo de cada película, y en el vector de cada persona esa columna vale 1. Con 64 factores, V mide películas × 65. El producto <code>V @ u</code> suma el sesgo solo, y por eso esta guía no lo trata aparte {DOC}.</p>'))

# ---------- explicar
add('<h3 id="ae-explicar">Por qué esta película: el puntaje, partido</h3>\n')
add(analogy('Una cuenta de restaurante compartida. El total es uno, pero se puede partir en lo que pidió cada comensal. Con ALS, el puntaje de una película se parte en lo que aporta cada película que te gustó.'))
add('<p>La fórmula de ALS da el vector de una persona como x = A⁻¹ b, y b es una suma: Σ c v, una v por cada película que eligió. Entonces el puntaje de una película i, vᵢᵀ x, también es una suma: cada película elegida j aporta cⱼ · vⱼᵀ A⁻¹ vᵢ. «Te recomendamos Toy Story 2 porque viste Toy Story» sale de esta cuenta, no de una regla escrita a mano. <code>implicit</code> trae la misma cuenta en <code>model.explain</code>; esta guía la escribe en <code>explicar.py</code> para que se vea, y una prueba comprueba que dan lo mismo.</p>\n')


def aportes():
    f = 'fml03e'
    b = []
    b.append(text(20, 30, 'El juguete de tests/test_explicar.py', 'dg-group'))
    for i, ln in enumerate(['V = [[1, 0], [0, 1], [1, 1]]', 'eligió 0 y 1, con c = 2; λ = 1',
                            'A = VᵀV + λI + Σ (c − 1) v vᵀ = [[4, 1], [1, 4]]', 'b = Σ c v = [2, 2]  →  x = A⁻¹ b = [0.4, 0.4]',
                            'puntaje de 2 = v₂ · x = 0.8']):
        b.append(text(20, 56 + i * 22, ln, 'dg-small dg-mono'))
    x0, sc = 470, 300
    b.append(text(x0, 30, 'aportes al puntaje de la película 2', 'dg-group'))
    b.append(f'<rect class="dg-layer" style="--c: var(--l-gpu)" x="{x0}" y="52" width="{0.4 * sc:g}" height="34" rx="6"/>')
    b.append(text(x0 + 60, 74, '0: 0.4', 'dg-small', 'middle'))
    b.append(f'<rect class="dg-layer" style="--c: var(--l-client)" x="{x0 + 0.4 * sc:g}" y="52" width="{0.4 * sc:g}" height="34" rx="6"/>')
    b.append(text(x0 + 180, 74, '1: 0.4', 'dg-small', 'middle'))
    b.append(f'<path class="dg-feedback" d="M{x0} 100 H{x0 + 0.8 * sc:g}"/>')
    b.append(text(x0 + 120, 120, 'total 0.8: el mismo puntaje', 'dg-small', 'middle'))
    b.append(text(x0, 150, 'aporte de j = cⱼ · vⱼᵀ A⁻¹ vᵢ', 'dg-small dg-mono'))
    b.append(text(20, 186, 'Con MovieLens, cada persona tiene decenas de películas elegidas: el informe muestra las cinco que más aportan.', 'dg-tiny'))
    return svg(f, 770, 204, 'El puntaje de ALS partido en aportes',
               'A la izquierda, la cuenta del juguete: V con tres películas, la persona eligió la 0 y la 1 con confianza 2 y lambda 1. A es 4, 1, 1, 4; b es 2, 2; '
               'x es 0.4, 0.4; el puntaje de la película 2 es 0.8. A la derecha, dos barras: la película 0 aporta 0.4 y la 1 aporta 0.4, que suman 0.8.', '\n'.join(b))


add(figure(aportes(), '<b>Figura ML03.7.</b> La cuenta de <code>tests/test_explicar.py</code>, hecha a mano. Las dos películas elegidas aportan lo mismo porque son simétricas.'))
add(callout('tradeoff', 'Lo que la explicación no es', '<p>Los aportes dicen qué películas empujan el puntaje dentro del modelo. No dicen por qué a la persona le gustaría la película, y pueden ser negativos: una película elegida puede restar. Úsalos para depurar el modelo y para un «porque viste…» honesto; no los presentes como la razón de la persona.</p>'))

# ---------- fold-in
add('<h3 id="ae-foldin">Alguien nuevo, sin reentrenar: el fold-in</h3>\n')
add(analogy('Llega un invitado a una mesa ya armada. Nadie reacomoda las sillas de los demás: se le busca el mejor lugar con la mesa como está.'))
add(f'<p>La ecuación de ALS para una persona solo usa V, que no cambia, y las películas que eligió. Para alguien que no estaba en el entrenamiento se usa la misma cuenta: con las películas que trae, sale su vector, y con su vector, su lista. Es el <dfn data-term="arranque-frio">arranque en frío</dfn> de <a href="{M44}#frio">M44</a> resuelto a medias: sirve para una persona nueva con algo de historia, no para una película nueva, que no tiene fila en V. La API lo expone como <code>POST /v1/para-ti</code>.</p>\n')
add(figure(flow('fml03i', 'El fold-in con el juguete de las pruebas',
                'Seis pasos: llegan las películas 10 y 999; en V solo existe la 10, y la 999 se ignora; la confianza es 1 más alfa, 2; se resuelve A x igual a b y sale x 0.6504 y menos 0.1626; '
                'se calculan los puntajes V x sin las vistas; la lista es 20 y 40.',
                [('Llegan', 'vistos: [10, 999]'), ('Índices en V', '[0]; la 999 se ignora'), ('Confianza', '1 + α = 2'),
                 ('A x = b', 'x = [0.6504, −0.1626]'), ('Puntajes', 'V · x, sin la 10'), ('Lista', '[20, 40]')], 'gpu'),
              '<b>Figura ML03.8.</b> El fold-in del juguete de <code>tests/test_api.py</code>, con α = 1 y λ = 0.1. La cuenta de A y b está en el recorrido de <a href="#paso-api">api.py</a>.'))

# ---------- diversidad
add('<h3 id="ae-diversidad">Diversidad: que la lista no repita lo mismo</h3>\n')
add(analogy('Una lista de diez canciones para alguien a quien le gustan los Beatles. Diez canciones de los Beatles son todas relevantes, y la lista es aburrida. Cambiar las dos últimas por algo parecido pero distinto pierde un poco de relevancia y gana mucho.'))
add('<p>El modelo puntúa cada película sola. Si las diez primeras son de la misma serie de películas, la lista es redundante aunque cada una esté bien puntuada. <dfn data-term="mmr">MMR</dfn> (maximal marginal relevance) reordena: elige de a una, y en cada paso gana la candidata con más (1 − peso) · relevancia − peso · parecido, donde el parecido es el coseno más alto con las ya elegidas, medido con los vectores de V. Con peso 0 es la lista de siempre. El reranking por diversidad se ve a fondo en M47; aquí lo usas como una perilla y mides lo que cuesta.</p>\n')
add(figure(compare('fml03m', 'MMR con tres candidatas',
                   'Tres candidatas con relevancia 1, 0.9 y 0.1; la 0 y la 1 tienen el mismo vector. Con peso 0, la lista de dos es 0 y 1, casi iguales. '
                   'Con peso 0.5, el segundo paso castiga a la 1 por su parecido con la 0, y elige la 2: la lista es 0 y 2.',
                   ['candidatas: 0 (1.0), 1 (0.9), 2 (0.1)', '0 y 1 tienen el mismo vector', 'paso 1: elige 0, la más relevante',
                    'paso 2: elige 1, la que sigue', 'lista: [0, 1], dos casi iguales'],
                   ['valor = 0.5 · relevancia − 0.5 · parecido', 'paso 1: elige 0 (vale 0.5)', 'paso 2: 1 vale 0.44 − 0.5 = −0.06',
                    '            2 vale 0 − 0 = 0', 'lista: [0, 2], una distinta'], 'Peso 0', 'Peso 0.5'),
              '<b>Figura ML03.9.</b> El juguete de <code>tests/test_diversidad.py</code>. La relevancia se normaliza entre 0 y 1 antes de restar: 1, 0.89 y 0.'))
add('<p>Para medir el resultado, el informe suma una columna: la <b>diversidad de géneros</b> de cada lista, 1 menos el Jaccard medio entre los géneros de cada par. Una lista con géneros {Acción, Drama}, {Acción} y {Comedia} tiene Jaccard 1/2, 0 y 0 en sus tres pares, y diversidad 1 − 1/6 = 5/6. Los géneros no los usa el modelo: son una vara independiente, y por eso sirven para medir.</p>\n')

# ---------- validación
add('<h3 id="ae-validacion">Las perillas, elegidas sin mirar la prueba</h3>\n')
add(analogy('Un estudiante que se entrena con el examen del año pasado. Si practica con el examen de este año, saca diez y no aprendió nada. La prueba se guarda para el final y se mira una vez.'))
add(f'<p>ALS tiene tres perillas: los factores (cuántos números por vector), la <dfn data-term="regularizacion">regularización</dfn> λ y α. BPR tiene factores, tasa de aprendizaje y λ. Con poca regularización y muchos factores, el modelo se aprende de memoria los positivos de cada persona y falla con los nuevos: el <dfn data-term="sobreajuste">sobreajuste</dfn> de <a href="{M44}#factorizacion-perdida">M44</a>. Para elegir, se prueba una rejilla de combinaciones y se queda la mejor. La trampa es elegirla mirando la prueba: el número que ganó es el mejor de 36 intentos, y sale más alto que lo que el modelo hará con datos nuevos. Por eso se saca una validación del entrenamiento, con la misma partición por tiempo de ML00.</p>\n')


def validacion():
    f = 'fml03w'
    b = []
    x0, W = 160, 560
    for i, (u, frac) in enumerate([('persona 1', 1.0), ('persona 2', 0.7), ('persona 3', 0.45)]):
        y = 40 + i * 40
        w = W * frac
        b.append(text(x0 - 12, y + 19, u, 'dg-small', 'end'))
        segs = [(0.81, 'service', 'entrenamiento de adentro'), (0.09, 'gpu', 'validación'), (0.10, None, 'prueba')]
        x = x0
        for fr, layer, lab in segs:
            ww = w * fr
            if layer:
                b.append(f'<rect class="dg-layer" style="--c: var(--l-{layer})" x="{x:g}" y="{y}" width="{ww:g}" height="28" rx="4"/>')
            else:
                b.append(f'<rect class="dg-warnbox" x="{x:g}" y="{y}" width="{ww:g}" height="28" rx="4"/>')
            x += ww
    b.append(text(x0 + 4, 32, 'entrenamiento de adentro (81 %)', 'dg-tiny'))
    b.append(text(x0 + W * 0.81 + 2, 32, 'valid.', 'dg-tiny'))
    b.append(text(x0 + W * 0.90 + 4, 32, 'prueba', 'dg-tiny'))
    b.append(text(x0, 182, 'tiempo de cada persona →', 'dg-tiny'))
    b.append(text(x0, 206, 'La rejilla entrena con lo de adentro y mide en la validación: 36 combinaciones de ALS, 12 de BPR.', 'dg-small'))
    b.append(text(x0, 226, 'La ganadora se entrena con todo el entrenamiento y se mide una sola vez en la prueba.', 'dg-small'))
    return svg(f, 770, 244, 'Entrenamiento de adentro, validación y prueba',
               'Tres personas con historias de distinto largo. Cada barra se parte por tiempo: el 81 por ciento es el entrenamiento de adentro, el 9 por ciento la validación, '
               'el 10 por ciento final la prueba. La rejilla entrena con lo de adentro y mide en la validación; la ganadora se mide una sola vez en la prueba.', '\n'.join(b))


add(figure(validacion(), '<b>Figura ML03.10.</b> La validación es el último 10&#8239;% del entrenamiento de cada persona, con la misma función de ML00. Las proporciones son de cada persona, no del total.'))
add(callout('fail', 'Qué pasa si eliges con la prueba', '<p>La falla 2 de <a href="#comprueba-fallas">Cómo comprobar</a> lo hace a propósito: busca las perillas sobre la prueba y compara el NDCG del ganador con el de la elección honesta. El ganador sobre la prueba siempre queda igual o más arriba, porque es el máximo de 36 números medidos con los mismos datos. Esa diferencia es optimismo, no modelo.</p>'))
