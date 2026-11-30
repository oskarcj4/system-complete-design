# ML03, parte 3: viaje, decisiones, cómo comprobar, limitaciones, repositorio, conectar y anexo.

# ---------------------------------------------------------------- viaje
add('<h2 id="viaje">El viaje de un dato</h2>\n')
add('<p>Un positivo de una persona, del entrenamiento a una lista servida por HTTP. Arriba, el entrenamiento; abajo, dos requests: una de alguien conocido y otra de alguien que llega con tres películas.</p>\n')
add(figure(seq('fml03q', 'El viaje de un positivo hasta la lista de una persona',
               'Tu terminal corre reco entrenar, que lee el entrenamiento, arma la confianza, entrena ALS y guarda als.npz. '
               'Después curl pide la lista del usuario 1; la API carga los factores la primera vez, multiplica V por el vector del usuario, saca lo visto y responde con fuente modelo. '
               'Luego curl manda tres películas a POST para-ti; la API resuelve la ecuación de ALS con V fija y responde con fuente fold-in.',
               [('t', 'terminal'), ('f', 'factores.py'), ('d', 'datos/'), ('a', 'api.py'), ('c', 'curl')],
               [('t', 'f', 'reco entrenar --modelo als', 'req'), ('f', 'd', 'lee train.parquet', 'req'), ('f', 'f', 'C = 1 + α · r, ALS 15 vueltas', 'req'),
                ('f', 'd', 'modelos/por-usuario/als.npz', 'res'),
                ('cut', 'la API arranca'),
                ('c', 'a', 'GET /v1/usuarios/1/para-ti', 'req'), ('a', 'd', 'npz, partición y títulos, la primera vez', 'req'),
                ('a', 'a', 'V · u, sin lo visto, top k', 'req'), ('a', 'c', '200, fuente modelo', 'res'),
                ('cut', 'alguien nuevo'),
                ('c', 'a', 'POST /v1/para-ti, tres películas', 'req'), ('a', 'a', 'A x = b con V fija', 'req'),
                ('a', 'c', '200, fuente fold-in', 'res')]),
              '<b>Figura ML03.11.</b> El viaje completo. Entre el entrenamiento y el servicio solo viaja un <code>.npz</code>; alguien nuevo no toca el disco.'))
add(table(['Paso', 'De → a', 'Qué viaja', 'Dónde queda'], [
    ['1', 'tu terminal → <code>factores.py</code>', 'el comando y el modelo', 'en ningún lado: es un proceso que termina'],
    ['2', '<code>datos/</code> → <code>factores.py</code>', 'el entrenamiento por usuario y las perillas elegidas', '<code>train.parquet</code> y <code>elegidos-por-usuario.json</code>'],
    ['3', 'dentro de <code>factores.py</code>', 'M, la confianza, U y V', 'en memoria, mientras dura el comando'],
    ['4', '<code>factores.py</code> → <code>datos/</code>', 'U, V, los ids de cada fila y las perillas', '<code>datos/modelos/por-usuario/als.npz</code>'],
    ['5', 'curl → <code>api.py</code>', 'el id, <code>k</code> y <code>diversidad</code>', 'la request; nada se guarda'],
    ['6', '<code>datos/</code> → <code>api.py</code>', 'los factores, lo que vio cada usuario y los títulos, una vez', 'la memoria de la API, hasta que se reinicia'],
    ['7', 'curl → <code>api.py</code>', 'una lista de películas, sin id de persona', 'la request; el vector calculado se descarta al responder'],
    ['8', '<code>api.py</code> → curl', 'la fuente, la versión, los milisegundos y la lista', 'en la pantalla de quien pidió'],
]))

# ---------------------------------------------------------------- decisiones
add('<h2 id="decisiones">Decisiones guiadas</h2>\n')
add('<p>Ocho decisiones de diseño de esta guía, en el orden en que aparecen. Cada una tiene su explicación y el enlace a la sección que la desarrolla.</p>\n')
add(predict('ml03-para-ti'))

# ---------------------------------------------------------------- comprueba
add('<h2 id="comprueba">Cómo comprobar que funciona</h2>\n')
add('<h3 id="comprueba-pruebas">Las pruebas, con ejemplos resueltos a mano</h3>\n')
add(step_map('tests', 'El código de los pasos 2 a 6.', 'Catorce pruebas nuevas en verde, más las dieciséis del laboratorio.',
             'Cada cuenta de Antes de empezar queda fijada en una prueba.', '<a href="#ae-factores">El juguete</a>', 'unos 25 min'))
add('<p>Las pruebas nuevas usan los juguetes de Antes de empezar: dos personas y cuatro películas para los factores y la API, tres películas para los aportes y MMR. Solo una entrena un modelo de verdad, chico y con semilla, para comparar la cuenta de <code>explicar.py</code> con la de <code>implicit</code>. Ninguna lee <code>datos/</code> ni sale a la red.</p>\n')
add(W('python', 'tests/test_factores.py', 'Comprueba la confianza, los k mejores, los índices y el recomendador con el juguete.', '<code>uv run pytest</code>.',
      'U y V de juguete, armados en la prueba.', 'Cuatro pruebas en verde o el valor que no coincide.', 'tests factores',
      ['Armar el juguete de la figura ML03.3 y un relleno fijo.', 'Comprobar que la confianza suma 1 + α a cada positivo y deja la matriz original como estaba.',
       'Comprobar que los k mejores sacan lo excluido y desempata por posición.', 'Comprobar los índices, quién no tiene vector y las listas de las dos personas, de alguien desconocido y con relleno.'],
      [('import numpy', [('U = np.array', 'El juguete de la figura ML03.3.'), ('def relleno', 'Un conteo fijo: D, A, B, C, sin lo visto.')]),
       ('def test_la_confianza', [('def test_la_confianza', 'α = 10: los dos positivos valen 11, y el original sigue en 1. Si <code>confianza</code> no copiara, entrenar cambiaría la matriz de quien la llamó.'),
                                  ('def test_top_k', 'Dos 0.9 empatan y gana la posición 1; pero la 1 está excluida, así que queda la 2. Pedir 5 con dos excluidas devuelve la única que queda.')]),
       ('def test_indices', [('def test_indices', 'La 999 no tiene columna y se descarta; el orden es el de lo que se pidió.'),
                             ('sin_positivos', 'Un usuario con fila de ceros, como el que deja <code>entrenar</code> a quien no tenía positivos: no tiene vector.'),
                             ('def test_el_recomendador', 'Las listas de la figura ML03.3: B y D para la persona 1, D y B para la 2.'),
                             ('r(99', 'Sin vector, el relleno. Con k = 4 quedan solo tres películas sin ver: no inventa una cuarta.')])]))
add(W('python', 'tests/test_explicar.py', 'Comprueba la ecuación de ALS, los aportes y que coinciden con <code>implicit</code>.', '<code>uv run pytest</code>.',
      'El juguete de la figura ML03.7 y una matriz al azar con semilla.', 'Tres pruebas en verde.', 'tests explicar',
      ['Comprobar A, b y x contra la cuenta a mano de la figura ML03.7.', 'Comprobar que los aportes suman el puntaje recalculado.',
       'Entrenar un ALS chico y comparar el total y los aportes con <code>model.explain</code>.'],
      [('import numpy', [('V = np.array', 'Tres películas en dos dimensiones; la 2 está entre las otras dos.'),
                         ('def test_el_factor', 'A = [[4, 1], [1, 4]], b = [2, 2] y x = [0.4, 0.4], como en la figura.')]),
       ('def test_los_aportes', [('def test_los_aportes', 'El total es v₂ · x = 0.8, y cada película elegida aporta la mitad.')]),
       ('def test_coincide', [('m = sparse.csr_array', 'Una matriz de 20 personas por 15 películas con un 30&#8239;% de positivos, siempre la misma por la semilla.'),
                              ('modelo.fit', 'Un ALS de 4 factores. <code>alpha</code> de <code>implicit</code> queda en su valor por defecto, pero no importa: <code>explain</code> lee la confianza de la matriz que le pasas.'),
                              ('u = int(np.argmax', 'La persona con más positivos, para que haya varios aportes que comparar.'),
                              ('assert dict(nuestro)', 'Mismo total y mismos aportes, con una tolerancia relativa de una milésima: las dos cuentas resuelven el mismo sistema por caminos distintos.')])]))
add(W('python', 'tests/test_diversidad.py', 'Comprueba MMR y la diversidad de géneros con el juguete de la figura ML03.9.', '<code>uv run pytest</code>.',
      'Tres vectores y tres listas de géneros.', 'Tres pruebas en verde.', 'tests diversidad',
      ['Con peso 0, MMR devuelve el orden de relevancia.', 'Con peso 0.5, salta a la que no se parece.', 'La diversidad del ejemplo es 5/6, y la de una sola película es 0.'],
      [('import numpy', [('V = np.array', 'La 0 y la 1 son la misma dirección; la 2 es perpendicular.'),
                         ('def test_sin_peso', 'La lista de siempre: 0 y 1.'),
                         ('def test_con_peso', 'La 1 vale −0.06 y la 2 vale 0: gana la 2.'),
                         ('def test_diversidad_de_generos', 'Tres pares con Jaccard 1/2, 0 y 0.')])]))
add(W('python', 'tests/test_api.py', 'Comprueba la API con factores de juguete, sin disco.', '<code>uv run pytest</code>.',
      'El juguete de la figura ML03.3 como <code>Datos</code>.', 'Cuatro pruebas en verde.', 'tests api',
      ['Armar unos <code>Datos</code> con el juguete, lo visto y un orden popular.', 'Reemplazar la carga de la app con <code>dependency_overrides</code>.',
       'Comprobar la lista de un conocido, la de un desconocido, el fold-in y los 422.'],
      [('import numpy', [('def datos_juguete', 'El mismo juguete, armado aquí para que este archivo no dependa de otro.'),
                         ('return api.Datos', 'La persona 1 vio la 10 y la 2 vio la 30; lo popular es D, A, B, C.')]),
       ('@pytest.fixture', [('dependency_overrides[api.datos]', 'La app llama a <code>datos_juguete</code> en lugar de leer el disco; al terminar, se limpia.'),
                            ('def test_usuario_conocido', 'La lista de la figura ML03.3, por HTTP.'),
                            ('def test_usuario_sin_fila', 'Sin vector: lo popular, y la respuesta lo dice.')]),
       ('def test_fold_in', [('ids(r) == [20, 40]', 'La cuenta de la figura ML03.8.'), ('"ignoradas"', 'La 999 se informa.'),
                             ('json={"vistos": [999]}', 'Sin ninguna conocida, lo popular.'), ('def test_parametros', 'Tres pedidos fuera de rango: 422 sin llegar a la función.')])]))
add(try_('uv run pytest -q', '<code>30 passed</code>: cuatro de <code>test_factores.py</code>, tres de <code>test_explicar.py</code>, tres de <code>test_diversidad.py</code>, cuatro de <code>test_api.py</code> y las dieciséis del laboratorio. La de <code>implicit</code> tarda un poco más: entrena un modelo.'))
add(errs([('assert 0.8123 == 0.8 ± 8.0e-07', 'en <code>test_los_aportes_suman…</code>: <code>ecuacion</code> no resta 1 a la confianza. Revisa <code>(c - 1)</code> en <code>explicar.py</code>.'),
          ('TypeError: … csr_array …', 'en <code>test_coincide…</code>: <code>confianza</code> devolvió un <code>csr_array</code>. Tiene que ser <code>sparse.csr_matrix</code>.')]))

add('<h3 id="comprueba-fallas">Las fallas, a propósito</h3>\n')
add(step_map('fallas busqueda api', 'Todo lo de los seis pasos.', 'Cinco fallas vistas, cada una con su síntoma.',
             'Sabes cómo se ve cada error antes de que te pase sin querer.', '<a href="#ae-validacion">Las perillas</a>', 'unos 50 min'))
add('<p>Las tres fallas de datos están en <code>fallas.py</code>; las otras dos se provocan con la API.</p>\n')
add(W('python', 'fallas.py', 'Muestra el sobreajuste, el optimismo de elegir con la prueba y las películas que el modelo no puede recomendar.',
      '<code>uv run python fallas.py sobreajuste</code>, <code>prueba</code> o <code>nuevas</code>.', 'El nombre del escenario.',
      'Dos columnas de NDCG, dos números para comparar o dos conteos.', 'fallas busqueda',
      ['Con sobreajuste: medir ALS en la validación con 8, 32, 128 y 256 factores, sin regularización casi y con la de <code>config.py</code>.',
       'Con prueba: elegir en la validación y medir una vez en la prueba; después buscar directo en la prueba y comparar el ganador.',
       'Con nuevas: contar los positivos de prueba de películas que no tienen columna en V, y a quién le pasa con todos.'],
      [('"""', [('def sobreajuste', 'La misma validación de <code>reco buscar</code>.'),
                ('for reg in (0.0001', 'Casi sin castigo, y con el de <code>config.py</code>.'),
                ('for k in (8, 32, 128, 256)', 'Cuatro tamaños de vector; solo cambian los factores y λ.')]),
       ('def prueba', [('honesto = busqueda.buscar', 'La búsqueda honesta, sin guardar nada.'),
                       ('real = busqueda.medir', 'La ganadora, entrenada con todo el entrenamiento y medida una sola vez en la prueba.'),
                       ('tramposo = busqueda.buscar', 'La misma rejilla, medida en la prueba: se queda con la mejor de 36.')]),
       ('def nuevas', [('conocidas = set', 'Las películas que tienen fila en V: las del entrenamiento.'),
                       ('fuera = sum', 'Positivos de prueba que ningún modelo de esta guía puede acertar.'),
                       ('sin_nada = sum', 'Usuarios cuya prueba es entera de películas nuevas: su recall es 0 con cualquier modelo.'),
                       ('ESCENARIOS =', 'Un nombre por falla; cualquier otro argumento imprime el uso.')])]))
add(fail(1, 'el sobreajuste', '<code>uv run python fallas.py sobreajuste</code>. Tarda: entrena ocho modelos.',
         'Dos bloques de cuatro líneas, uno por regularización, con el NDCG en la validación de cada tamaño. Compara las dos columnas en 256 factores: si la de 0.0001 queda por debajo de la de 0.1, más vectores sin castigo aprendieron de memoria. Compara también los segundos: el costo crece con los factores.',
         f'Un modelo más grande no es uno mejor. La regularización es lo que deja usar la capacidad sin aprenderse a cada persona (<a href="{M44}#factorizacion-perdida">M44</a>). Si la falla no aparece con estos datos, ya sabes algo: MovieLens small no alcanza para sobreajustar ALS con 256 factores, y lo que limita es otra cosa.',
         'No hay nada que deshacer: no guarda nada.'))
add(fail(2, 'elegir las perillas con la prueba', '<code>uv run python fallas.py prueba</code>. Tarda lo de dos búsquedas.',
         'Dos números al final: <code>elegido en validación y medido una vez en la prueba</code> y <code>el mejor de 36 medidos en la prueba</code>. El segundo es igual o más alto que el primero: es el máximo de una lista que incluye al primero, porque ALS con la misma semilla entrena igual dos veces.',
         'La diferencia es optimismo puro: si informaras el segundo número, prometerías un NDCG que el modelo no va a dar con datos nuevos. Es la misma trampa que la fuga del futuro de <a href="../modules/m43-datos-recomendacion.html#fugas">M43</a>, con perillas en lugar de datos.',
         'No hay nada que deshacer: no pisa el CSV ni el JSON de la búsqueda.'))
add(fail(3, 'las películas que el modelo no conoce', '<code>uv run python fallas.py nuevas</code>.',
         'Dos líneas: <code>positivos de prueba: …; de películas sin columna en V: … (… %)</code> y <code>usuarios con todos sus positivos de prueba fuera de V: … de …</code>.',
         f'Ese porcentaje es un techo: ningún modelo de esta guía lo acierta, y el informe lo cuenta como fallo de todos por igual. Es el arranque en frío de una película (<a href="{M44}#frio">M44</a>), que el fold-in no resuelve: el fold-in arma una persona nueva con V fija, pero no le agrega filas a V.',
         'No hay nada que deshacer.'))
add(fail(4, 'el fold-in con BPR', 'Detén la API y levántala con BPR: <code>RECO_MODELO=bpr uv run reco servir</code>. Después, el mismo <code>curl -X POST</code> del paso 6.',
         '<code>{"detail":"el fold-in necesita ALS: BPR no tiene una fórmula cerrada"}</code> con <code>409</code> (agrega <code>-w "%{http_code}"</code> a curl para verlo). El <code>GET</code> de un usuario conocido sí funciona, con <code>"modelo":"bpr"</code>.',
         'Elegir el modelo por su NDCG también elige qué puede hacer el servicio. Si el informe dice que BPR ordena mejor, ganas en la lista de los conocidos y pierdes a los nuevos, o los mandas a lo popular. Es una decisión de producto, no un detalle.',
         'Detén la API y levántala sin la variable: <code>uv run reco servir</code>.',
         before='los factores de BPR entrenados, con <code>reco entrenar</code>.'))
add(fail(5, 'un k fuera de rango', '<code>curl -s -o /dev/null -w "%{http_code}\\n" "http://127.0.0.1:8000/v1/usuarios/1/para-ti?k=51"</code> y lo mismo con <code>diversidad=1.5</code>.',
         '<code>422</code> las dos veces. Con <code>k=50</code> y <code>diversidad=1</code>, <code>200</code>.',
         'Sin el tope, una request con <code>k=100000</code> ordenaría el catálogo entero y armaría una respuesta enorme: la validación es la primera defensa contra un pedido caro, antes que cualquier límite de tasa.',
         'No hay nada que deshacer.'))

add('<h3 id="comprueba-informe">El informe, leído con sus intervalos</h3>\n')
add(step_map('informe dinforme', 'El CSV del paso 4 y lo que imprimió <code>reco entrenar</code>.', 'Un modelo elegido para la API, con su razón.',
             'Sabes si los vectores le ganan a lo popular, a qué costo y cuánto cuesta la diversidad.', f'<a href="{ML1}#ae-pareada">La diferencia pareada</a>', 'unos 20 min'))
add('<p>Abre <code>datos/informe/por-usuario-k10-d0.3.csv</code> y llena esta tabla con tus números. No hay valores de referencia: no se corrió en ninguna máquina para escribir esta guía.</p>\n')
add(table(['Variante', 'NDCG@10 [intervalo]', 'ndcg_vs_conteo [intervalo]', 'Cobertura', 'Diversidad', 'Qué dice'], [
    ['azar', '', '', '', '', 'El piso: todo lo demás tiene que estar muy por encima.'],
    ['conteo', '', '+0.0000 [+0.0000, +0.0000]', '', '', 'La línea base; si esta fila no da cero, el orden de usuarios está mal.'],
    ['als', '', '', '', '', 'Si el intervalo queda entero arriba de cero, le gana al conteo.'],
    ['bpr', '', '', '', '', 'Compárala con ALS: la que gane se sirve, con lo que dice la falla 4.'],
    ['als-diverso', '', '', '', '', 'Lo que cuesta la diversidad: compárala con la fila de ALS.'],
    ['coseno de ML02, si lo hiciste', '', '', '', '', 'Contar pares contra aprender vectores, con la misma partición.'],
]))
add('<p>Y una tabla de costo, con lo que imprimieron <code>reco entrenar</code> y <code>reco informe</code>:</p>\n')
add(table(['Modelo', 'Segundos de entrenamiento', 'MB de factores', 'Combinaciones de la búsqueda', 'ms de una request (paso 6)'], [
    ['ALS', '', '', '36', ''],
    ['BPR', '', '', '12', 'no aplica: la API sirve uno'],
]))
add('<p>Tres lecturas. Primero, el intervalo de la diferencia contra el conteo: si cruza el cero, empatan con estos usuarios, aunque una media sea más alta. MovieLens small tiene 610 usuarios, y un intervalo ancho es lo esperable. Segundo, la cobertura: un modelo que gana en NDCG con la misma cobertura que el conteo recomienda lo popular con otro nombre. Tercero, la fila diversa: cuánto NDCG pierde por cuánta diversidad gana. Una caída dentro del intervalo es casi gratis; una caída grande con poca ganancia dice que el peso de 0.3 es mucho para este catálogo.</p>\n')
add(callout('tradeoff', 'Lo que el informe no mide', '<p>El NDCG premia acertar lo que la persona vio después, y lo que vio después depende de lo que le mostraron. Una lista más diversa puede perder offline y ganar en producción, porque le muestra algo que no habría encontrado sola; el informe no lo puede ver. Esa pregunta se responde con una prueba A/B, que es el tema de M51.</p>'))

# ---------------------------------------------------------------- limitaciones
add('<h2 id="limitaciones">Limitaciones</h2>\n')
add(f'<ul>\n<li><b>Lo que no hace.</b> No sabe nada de una película nueva: sin fila en V, no aparece en ninguna lista hasta el próximo entrenamiento (falla 3). No usa el contexto (la hora, el dispositivo, lo que la persona acaba de mirar), ni el contenido de las películas: los géneros solo se usan para medir. No ordena con un modelo de ranking: el puntaje del producto es la lista. El reranking por margen o por reglas de negocio no está; la diversidad, sí.</li>\n'
    '<li><b>Dónde se rompe.</b> El puntaje de una persona multiplica todo V por su vector: con millones de películas, eso es demasiado por request. Ahí entra la búsqueda de vecinos aproximada, que es ML04 y <a href="../modules/m45-recuperacion.html">M45</a>. El entrenamiento crece con los positivos y con los factores al cuadrado; MovieLens small entra holgado.</li>\n'
    '<li><b>Riesgos que quedan.</b> La API no tiene autenticación y escucha solo en <code>127.0.0.1</code>. <code>POST /v1/para-ti</code> acepta cualquier lista: alguien puede sondear el modelo con listas armadas para ver qué responde. Los factores resumen los gustos de cada persona: un <code>.npz</code> filtrado dice qué vio la gente, aunque no tenga nombres.</li>\n'
    '<li><b>Los modelos viejos.</b> La API carga los factores una vez. Reentrenar no cambia lo que sirve hasta reiniciarla, y la <code>version</code> de la respuesta es la forma de saber cuál está sirviendo.</li>\n</ul>\n')
add('<h3 id="limitaciones-costo">Costo y latencia, con la cuenta a mano</h3>\n')
add('<p>Supuesto: V tiene como mucho una fila por película de MovieLens small, 9 742, con 64 factores en float32. El número real lo imprime <code>reco entrenar</code>.</p>\n')
add(table(['Qué', 'Cuenta', 'Resultado'], [
    ['U de ALS', '610 × 64 × 4 B', '156 160 B, unos 0.16 MB'],
    ['V de ALS, como mucho', '9 742 × 64 × 4 B', '2 493 952 B, unos 2.5 MB'],
    ['VᵀV en la API, en float64', '64 × 64 × 8 B', '32 768 B'],
    ['El puntaje de un usuario conocido', '9 742 × 64 multiplicaciones y sumas', '623 488, un producto de matriz por vector'],
    ['MMR sobre 100 candidatas', '100 × 100 cosenos de 64 números', '640 000 multiplicaciones'],
    ['El fold-in', 'un sistema de 64 × 64, más el puntaje', 'unos 87 000 pasos para resolver (64³ / 3), más los 623 488 del puntaje'],
    ['La búsqueda de ALS', '36 entrenamientos con lo de adentro', '36 veces los segundos de un entrenamiento, como mucho'],
], right=(2,)))
add('<p>No hay costo de API ni de GPU: todo es CPU de tu máquina. Lo que mides en el paso 6 son milisegundos de un producto de matriz por vector; si dan pocos, la cuenta de arriba explica por qué no hizo falta una caché.</p>\n')
add('<h3 id="limitaciones-produccion">Qué cambia en producción</h3>\n')
add('<ul>\n<li>El entrenamiento corre por lotes, cada noche o cada pocas horas, sobre una ventana de eventos, y deja los factores con una versión. La API los recarga sin reiniciarse, cambiando un puntero cuando la versión nueva está entera.</li>\n'
    '<li>Los vectores de las películas van a un índice de vecinos aproximado, y la API pide los cientos más cercanos al vector de la persona en lugar de puntuar todo el catálogo (ML04 y M45).</li>\n'
    '<li>Los factores no son la lista final: son una de las fuentes de candidatas, y un modelo de ranking con más señales ordena lo que llega (<a href="../modules/m46-ranking.html">M46</a>).</li>\n'
    '<li>El fold-in corre con lo que la persona hizo en la sesión, para que una cuenta nueva tenga lista desde el primer clic.</li>\n'
    '<li>El peso de la diversidad y el modelo se eligen con una prueba A/B sobre lo que la gente hace, no con el NDCG offline.</li>\n</ul>\n')

# ---------------------------------------------------------------- repositorio y conectar
add(repo_box('ml03', 'Sube el proyecto a un repositorio propio, por ejemplo <code>ml03-para-ti</code>, y pega aquí el enlace. Revisa con <code>git status</code> que <code>datos/</code> no aparezca: la licencia de MovieLens no permite redistribuir el conjunto, y los factores lo resumen.', [
    ('herramientas', '<code>uv sync</code> instaló el proyecto con <code>implicit==0.7.3</code>.'),
    ('laboratorio', 'Copiaste el laboratorio y <code>reco --help</code> lista once comandos.'),
    ('entrenar', '<code>reco entrenar</code> guardó ALS y BPR, y anotaste segundos y MB de los dos.'),
    ('buscar', '<code>reco buscar</code> eligió las perillas de los dos modelos en la validación.'),
    ('pruebas', '<code>uv run pytest</code> dice <code>30 passed</code>.'),
    ('informe', 'Llenaste las dos tablas del informe y sabes qué modelo sirves y por qué.'),
    ('api', 'La API respondió a un conocido, a un desconocido y a alguien nuevo con el fold-in.'),
    ('fallas', 'Provocaste las cinco fallas y viste su síntoma.'),
]))
add(connect([
    ('ML00, el laboratorio', f'Las métricas, la partición y la matriz que esta guía usa sin cambios; la partición vuelve dos veces, para la prueba y para la validación. <a href="{ML0}">ML00</a>.'),
    ('ML01, la línea base', f'El conteo es la fila de referencia, el relleno y la lista de quien no tiene vector; el bootstrap da los intervalos. <a href="{ML1}">ML01</a>.'),
    ('ML02, comprados juntos', f'La otra forma de usar la misma matriz: contar pares en lugar de aprender vectores. Su fila del informe es la comparación directa. <a href="{ML2}">ML02</a>.'),
    ('M44, los modelos clásicos', f'La factorización, la pérdida y el sobreajuste, ALS con confianza, BPR y el arranque en frío. <a href="{M44}#factorizacion">M44</a>, <a href="{M44}#implicito">feedback implícito</a>, <a href="{M44}#bpr">BPR</a> y <a href="{M44}#frio">arranque en frío</a>, y los términos <a href="../glosario.html#t-als">ALS</a> y <a href="../glosario.html#t-bpr">BPR</a> en el glosario.'),
]))

# ---------------------------------------------------------------- anexo
add('<h2 id="anexo-laboratorio">Anexo: el laboratorio por dentro</h2>\n')
add(f'<p>Los módulos y las pruebas de ML00 y ML01 que usa esta guía, sin cambios, para copiarlos. El recorrido de cada uno, línea por línea, está en la guía de donde viene, y cada archivo enlaza a él. Vuelve al <a href="#paso-laboratorio">paso 1</a> cuando los tengas.</p>\n')
LAB = [
    ('anexo-datos', 'Los datos: descargar y convertir', [
        ('reco/descargar.py', 'Baja MovieLens small de GroupLens y comprueba su MD5.', '<code>reco descargar</code>.', 'La URL de <code>config.py</code>.', 'El zip y los CSV en <code>datos/crudo/</code>.', 'laboratorio crudo grouplens', ML0, 'paso-descargar'),
        ('reco/convertir.py', 'Pasa los CSV a Parquet con tipos y nombres en español.', '<code>reco convertir</code>.', 'Los CSV de <code>datos/crudo/</code>.', '<code>ratings.parquet</code> y <code>peliculas.parquet</code>.', 'laboratorio parquet', ML0, 'paso-convertir')]),
    ('anexo-particion', 'La partición y la matriz', [
        ('reco/partir.py', 'Separa entrenamiento y prueba por tiempo, global o por usuario.', '<code>reco partir</code>, la búsqueda (para la validación) y todos los pasos, con <code>partir.cargar</code>.', 'Las calificaciones en Parquet.', 'Dos Parquet por modo en <code>datos/particion/</code>.', 'laboratorio particion', ML0, 'paso-partir'),
        ('reco/matriz.py', 'Arma la matriz de positivos en CSR.', '<code>factores.py</code>, <code>busqueda.py</code> y <code>reco matriz</code>.', 'El entrenamiento.', 'M, los ids de usuarios y los de películas, ordenados.', 'laboratorio', ML0, 'paso-matriz')]),
    ('anexo-medir', 'Medir: métricas, evaluador, azar e intervalos', [
        ('reco/metricas.py', 'Recall@k, NDCG@k y cobertura.', '<code>evaluar.py</code>.', 'Una lista y lo relevante.', 'Un número por usuario.', 'laboratorio', ML0, 'paso-metricas'),
        ('reco/evaluar.py', 'Mide un recomendador usuario por usuario.', '<code>informe.py</code> y <code>busqueda.py</code>.', 'Un recomendador, el entrenamiento y la prueba.', 'Una fila por usuario.', 'laboratorio', ML0, 'paso-evaluar'),
        ('reco/azar.py', 'El recomendador al azar, con semilla.', '<code>informe.py</code> y <code>reco azar</code>.', 'El catálogo.', 'Una lista al azar sin lo visto.', 'laboratorio', ML0, 'paso-azar'),
        ('reco/bootstrap.py', 'El intervalo de una media y el de una diferencia pareada.', '<code>informe.py</code>.', 'Un arreglo por usuario, o dos.', 'La media y su intervalo del 95 %.', 'laboratorio', ML1, 'paso-bootstrap')]),
    ('anexo-pruebas', 'Las pruebas del laboratorio', [
        ('tests/test_metricas.py', 'Las métricas con listas resueltas a mano.', '<code>uv run pytest</code>.', 'Listas de juguete.', 'Siete pruebas.', 'tests', ML0, 'archivo-tests-test-metricas-py'),
        ('tests/test_partir.py', 'Que la partición no mezcla el futuro.', '<code>uv run pytest</code>.', 'Calificaciones de juguete.', 'Tres pruebas.', 'tests', ML0, 'archivo-tests-test-partir-py'),
        ('tests/test_evaluar.py', 'Que el evaluador no premia lo ya visto.', '<code>uv run pytest</code>.', 'Un recomendador de juguete.', 'Una prueba.', 'tests', ML0, 'archivo-tests-test-evaluar-py'),
        ('tests/test_bootstrap.py', 'Los intervalos del bootstrap.', '<code>uv run pytest</code>.', 'Arreglos de juguete.', 'Cinco pruebas.', 'tests', ML1, 'archivo-tests-test-bootstrap-py')]),
]
for hid, titulo, files in LAB:
    add(f'<h3 id="{hid}">{titulo}</h3>\n')
    for path, que, quien, entra, sale, where, guia, ancla in files:
        nombre = 'ML00' if guia == ML0 else 'ML01'
        add(whole('python', path, rd(path), que, quien, entra, sale, where))
        add(f'<p class="more-link">El recorrido: <a href="{guia}#{ancla}">{nombre}</a>.</p>\n')
