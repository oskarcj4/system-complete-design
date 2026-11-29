# ML04, parte 3: viaje, decisiones, cómo comprobar, limitaciones, repositorio, conectar y anexo.

# ---------------------------------------------------------------- viaje
add('<h2 id="viaje">El viaje de un dato</h2>\n')
add('<p>Un positivo de una persona, del entrenamiento a los candidatos servidos por HTTP, y una película nueva que entra al índice sin reconstruirlo.</p>\n')
add(figure(seq('fml04q', 'El viaje de un positivo hasta los candidatos de una persona',
               'Tu terminal corre reco entrenar: torres.py lee el entrenamiento, arma los pares, entrena diez épocas y guarda el modelo y los vectores. '
               'Después reco indexar construye el HNSW con los vectores de las películas y lo guarda. '
               'Con la API arriba, curl pide los candidatos del usuario 1; la API carga todo la primera vez, busca el vector del usuario en el HNSW, saca lo visto y responde. '
               'Luego curl manda una película nueva; la API la pasa por la torre de ítem con el id 0, la agrega al índice y responde 201.',
               [('t', 'terminal'), ('m', 'torres.py'), ('x', 'indices.py'), ('d', 'datos/'), ('a', 'api.py'), ('c', 'curl')],
               [('t', 'm', 'reco entrenar', 'req'), ('m', 'd', 'lee train.parquet', 'req'), ('m', 'm', 'pares, 10 épocas, softmax del lote', 'req'),
                ('m', 'd', 'torres.pt y torres.npz', 'res'),
                ('t', 'x', 'reco indexar', 'req'), ('x', 'd', 'V de las películas', 'req'), ('x', 'd', 'torres-hnsw.faiss', 'res'),
                ('cut', 'la API arranca'),
                ('c', 'a', 'GET /v1/usuarios/1/candidatos', 'req'), ('a', 'd', '.pt, .npz y .faiss, la primera vez', 'req'),
                ('a', 'a', 'HNSW con u, sin lo visto', 'req'), ('a', 'c', '200, fuente indice', 'res'),
                ('cut', 'una película nueva'),
                ('c', 'a', 'POST /v1/peliculas', 'req'), ('a', 'a', 'torre de ítem con id 0, idx.add', 'req'),
                ('a', 'c', '201, vectores + 1', 'res')]),
              '<b>Figura ML04.11.</b> El viaje completo. Entre el entrenamiento y el servicio viajan tres archivos; la película nueva vive solo en la memoria de la API.'))
add(table(['Paso', 'De → a', 'Qué viaja', 'Dónde queda'], [
    ['1', 'tu terminal → <code>torres.py</code>', 'el comando, el modo y las opciones', 'en ningún lado: es un proceso que termina'],
    ['2', '<code>datos/</code> → <code>torres.py</code>', 'el entrenamiento por usuario y las películas', '<code>train.parquet</code> y <code>peliculas.parquet</code>'],
    ['3', 'dentro de <code>torres.py</code>', 'los pares, los lotes, los logits y los gradientes', 'en memoria, mientras dura el comando'],
    ['4', '<code>torres.py</code> → <code>datos/</code>', 'los pesos, U, V y los ids de cada fila', '<code>datos/modelos/por-usuario/torres.pt</code> y <code>torres.npz</code>'],
    ['5', '<code>datos/</code> → <code>indices.py</code> → <code>datos/</code>', 'V, y el grafo construido con ella', '<code>datos/indices/por-usuario/torres-hnsw.faiss</code>'],
    ['6', 'curl → <code>api.py</code>', 'el id, <code>k</code> y <code>solo_stock</code>', 'la request; nada se guarda'],
    ['7', '<code>datos/</code> → <code>api.py</code>', 'el modelo, los vectores, el índice, lo visto y los títulos, una vez', 'la memoria de la API, hasta que se reinicia'],
    ['8', 'curl → <code>api.py</code>', 'id, título y géneros de una película nueva', 'el índice en memoria; el disco no cambia'],
    ['9', '<code>api.py</code> → curl', 'la fuente, la versión, los milisegundos y los candidatos', 'en la pantalla de quien pidió'],
]))

# ---------------------------------------------------------------- decisiones
add('<h2 id="decisiones">Decisiones guiadas</h2>\n')
add('<p>Ocho decisiones de diseño de esta guía, en el orden en que aparecen. Cada una tiene su explicación y el enlace a la sección que la desarrolla.</p>\n')
add(predict('ml04-dos-torres'))

# ---------------------------------------------------------------- comprueba
add('<h2 id="comprueba">Cómo comprobar que funciona</h2>\n')
add('<h3 id="comprueba-pruebas">Las pruebas, con ejemplos resueltos a mano</h3>\n')
add(step_map('tests', 'El código de los pasos 2 a 8.', 'Dieciocho pruebas nuevas en verde, más las dieciséis del laboratorio.',
             'Cada cuenta de Antes de empezar queda fijada en una prueba.', '<a href="#ae-lote">Aprender con el lote</a>', 'unos 30 min'))
add('<p>Las pruebas nuevas usan juguetes de dos dimensiones que se resuelven a mano. Ninguna lee <code>datos/</code>, ninguna necesita PostgreSQL ni Ollama, y ninguna entrena un modelo de verdad: las torres se prueban con vectores puestos a mano y con un modelo sin entrenar.</p>\n')
add(W('python', 'tests/test_torres.py', 'Comprueba la pérdida, la corrección, las colisiones, la frecuencia y la forma de los vectores.', '<code>uv run pytest</code>.',
      'Tensores de juguete.', 'Cinco pruebas en verde o el valor que no coincide.', 'tests torres',
      ['La pérdida sin corrección con la identidad: ln(1 + e^−1) por fila.', 'La misma con q = [0.5, 0.25]: la cuenta de la figura ML04.7.',
       'Dos filas con la misma película: la columna de la otra queda tapada y la pérdida es 0.', 'La frecuencia de tres ejemplos, y que las torres devuelven vectores de largo 1.'],
      [('import math', [('I2 = torch.eye', 'La identidad de 2 × 2: dos personas y dos películas, cada una alineada con la suya.'),
                        ('def test_perdida_sin', 'Logits [[1, 0], [0, 1]] con temperatura 1: cada fila pierde −ln(e / (e + 1)) = ln(1 + e^−1) = 0.3133.'),
                        ('def test_perdida_con', 'La fila 0 pierde 0.5514 y la 1, 0.1689: la cuenta de la figura ML04.7, con una tolerancia de una diezmilésima por el redondeo.')]),
       ('def test_la_misma', [('def test_la_misma', 'Las dos filas eligieron la película 7. Sin tapar las colisiones, cada una tendría su positiva en 0 y la otra en 1, y perdería 1.31.'),
                              ('torch.tensor([7, 7])', 'Con la colisión tapada, la única columna que queda en cada fila es la propia: la pérdida es 0.'),
                              ('def test_log_frecuencia', 'Tres ejemplos: dos de la 1 y uno de la 2. q vale 2/3 y 1/3.'),
                              ('def test_las_torres', 'Una historia toda en relleno, una con dos películas, y dos películas: todas salen con norma 1.')])]))
add(W('python', 'tests/test_catalogo.py', 'Comprueba la numeración, los géneros, el stock y los pares de entrenamiento.', '<code>uv run pytest</code>.',
      'Cuatro películas y tres calificaciones de juguete.', 'Cinco pruebas en verde.', 'tests catalogo',
      ['Solo las películas del entrenamiento tienen número, y lo desconocido vale 0.', 'Cada género pesa 1 dividido por cuántos tiene la película.',
       'El stock no depende del orden en que se pide.', 'Los pares siguen el tiempo, saltan lo que no es positivo y rellenan con ceros a la izquierda.'],
      [('import numpy', [('PELICULAS =', 'Cuatro películas desordenadas a propósito; la 20 no tiene géneros.'),
                         ('TRAIN =', 'Solo la 10 y la 30 están en el entrenamiento.'),
                         ('def test_numeros', 'La 10 es la 1 y la 30 es la 2, por orden de id; la 20 vale 0.'),
                         ('def test_generos', 'La 10 tiene dos géneros y vale 0.5 en cada uno; la tabla tiene la fila 0 en ceros, la de la 10 y la de la 30.')]),
       ('def test_stock', [('def test_stock', 'Los mismos ids en orden inverso dan las mismas marcas, al revés.'),
                           ('def test_rellenar', 'Recorta a los últimos y rellena adelante.'),
                           ('ts = pd.to_datetime', 'El orden de las filas no es el del tiempo: la prueba falla si <code>pares</code> no ordena.'),
                           ('usuarios, actual', 'La historia para servir son los dos últimos positivos: la 20 y la 30.')])]))
add(W('python', 'tests/test_indices.py', 'Comprueba la búsqueda exacta, el filtro durante, el HNSW filtrado y el recall contra la exacta.', '<code>uv run pytest</code>.',
      'Cuatro vectores de juguete y 200 al azar con semilla.', 'Cuatro pruebas en verde.', 'tests indices',
      ['La exacta ordena por producto interno.', 'Con permitidas, solo devuelve esas, y rellena con −1.', 'El HNSW filtrado nunca devuelve una prohibida.',
       'El recall contra la exacta cuenta coincidencias, sin importar el orden.'],
      [('import numpy', [('V = np.array', 'La 0 y la 1 casi iguales, la 2 perpendicular y la 3 en el medio.'),
                         ('assert pos.tolist() == [[0, 1, 3]]', 'Con la consulta [1, 0], los productos son 1, 0.9, 0 y 0.5.'),
                         ('permitidas=np.array([2, 3])', 'Solo la 2 y la 3: primero la 3 (0.5), después la 2 (0) y un hueco.')]),
       ('def test_hnsw', [('X /= np.linalg', '200 vectores de largo 1 en 8 dimensiones.'),
                          ('assert devueltas and', 'Devuelve algo, y todo lo que devuelve es múltiplo de 10. No se pide un número exacto: el HNSW es aproximado.'),
                          ('def test_recall_contra', 'Un hueco cuenta como fallo: 2/3. El orden no importa: 1.')])]))
add(W('python', 'tests/test_api.py', 'Comprueba la API con un servicio de juguete: los candidatos, el filtro, lo popular, la película nueva y los 422.', '<code>uv run pytest</code>.',
      'Dos personas y cuatro películas en dos dimensiones.', 'Cuatro pruebas en verde.', 'tests api',
      ['Armar un servicio con los vectores de juguete, una búsqueda exacta, lo visto, lo popular y una torre de ítem falsa.',
       'Reemplazar la carga de la app con <code>dependency_overrides</code>.', 'Comprobar los candidatos con y sin filtro, a alguien sin vector, la película nueva y los rangos.'],
      [('import numpy', [('VEC = {', 'Los mismos cuatro vectores de <code>test_indices.py</code>; la persona 1 es [1, 0] y la 2 es [0, 1].'),
                         ('lambda titulo, generos', 'La torre de ítem, reemplazada por una constante: toda película nueva vale [0.95, 0].'),
                         ('s.stock =', 'La 20 no tiene stock.')]),
       ('@pytest.fixture', [('dependency_overrides[api.servicio]', 'La app usa el juguete en lugar de leer el disco; al terminar, se limpia.'),
                            ('def test_candidatos_sin', 'La persona 1 vio la 10: quedan la 20 (0.9) y la 40 (0.5).'),
                            ('params={"k": 2, "solo_stock": True}', 'Sin la 20: la 40 y la 30.'),
                            ('cliente.get("/v1/usuarios/99', 'Sin vector: lo popular, D y A.')]),
       ('def test_pelicula_nueva', [('vectores"] == 5', 'Entró: el índice tiene cinco vectores.'),
                                    ('params={"k": 1}', 'Su 0.95 le gana al 0.9 de la 20: es la primera de la persona 1, sin reconstruir nada.'),
                                    ('status_code == 409', 'La misma película otra vez.'),
                                    ('"Western"', 'Un género que el juguete no conoce.'),
                                    ('def test_parametros', 'k fuera de 1 a 500: 422 sin llegar a la función.')])]))
add(try_('uv run pytest -q', '<code>34 passed</code>: cinco de <code>test_torres.py</code>, cinco de <code>test_catalogo.py</code>, cuatro de <code>test_indices.py</code>, cuatro de <code>test_api.py</code> y las dieciséis del laboratorio.'))
add(errs([('assert 1.3132… == 0.0 ± 1.0e-06', 'en <code>test_la_misma_pelicula…</code>: <code>perdida</code> no tapa las colisiones. Revisa <code>choque</code> y <code>masked_fill</code> en <code>torres.py</code>.'),
          ('assert [[1.0, 0.899…, 0.5]] == [[0, 1, 3]]', 'en <code>test_exacta…</code>: <code>buscar</code> devuelve los arreglos en el orden de FAISS, puntajes primero. Revisa su <code>return</code> en <code>indices.py</code>: posiciones primero.')]))

add('<h3 id="comprueba-fallas">Las fallas, a propósito</h3>\n')
add(step_map('fallas indices pg api', 'Todo lo de los ocho pasos.', 'Cuatro fallas vistas, cada una con su síntoma.',
             'Sabes cómo se ve cada error antes de que te pase sin querer.', '<a href="#ae-frescura">Un índice que cambia</a>', 'unos 45 min'))
add('<p>Las tres fallas de datos están en <code>fallas.py</code>; la cuarta se provoca con la API.</p>\n')
add(W('python', 'fallas.py', 'Muestra un índice viejo, un filtro que deja pasar muy poco y lo que cambia sin la corrección por frecuencia.',
      '<code>uv run python fallas.py viejo</code>, <code>filtro</code> o <code>logq</code>.', 'El nombre del escenario.',
      'Dos o tres líneas por escenario, para comparar.', 'fallas indices pg',
      ['Con viejo: medir con la partición global un índice con las películas del entrenamiento y otro con todo el catálogo, y contar los positivos de películas nuevas que encuentra cada uno.',
       'Con filtro: dejar el stock en 2&#8239;% y comparar filtrar después con filtrar durante, en FAISS y en pgvector.',
       'Con logq: medir qué parte de cada lista sale de las 100 más populares, con y sin la corrección.'],
      [('"""', [('def viejo', 'La partición global: las películas de la prueba pueden haber salido después de la fecha de corte.'),
                ('partir.cargar("global")', 'Necesita la partición y el modelo en modo global.'),
                ('for etiqueta, solo in', 'Dos índices con los mismos vectores: solo cambia qué películas entran.'),
                ('indices.construir("hnsw", esp.V)', 'Construido en el momento, sin guardarlo.')]),
       ('nuevas = aciertos = 0', [('nuevas += len', 'Positivos de prueba de películas que no estaban en el entrenamiento.'),
                                  ('aciertos += len', 'Cuántos de esos aparecieron entre los 100 candidatos.'),
                                  ('print(f"{etiqueta}: {len(esp.movies)}', 'Vectores, recall@100 y los positivos nuevos encontrados.'),
                                  ('def _relleno', 'Pasa listas de largo variable a un arreglo con −1, como lo devuelve FAISS.')]),
       ('def filtro', [('def filtro', 'Un 2&#8239;% de stock, sin tocar <code>config.py</code>.'),
                       ('exacta, _ = indices.buscar', 'La vara: la exacta, filtrando durante.'),
                       ('despues = _relleno', 'Pedir 100 y quedarse con los que tienen stock.'),
                       ('durante, _ = indices.buscar', 'El selector dentro de la búsqueda, como lo hacen la API y <code>reco candidatos --solo-stock</code>.')]),
       ('    try:', [('except SystemExit', 'Sin base, la parte de pgvector se salta con un aviso.'),
                     ('catalogo.en_stock(esp.movies, fraccion))', 'La tabla con el 2&#8239;% de stock.'),
                     ('for iterativo in', 'El mismo <code>WHERE en_stock</code>, con y sin escaneo iterativo.'),
                     ('catalogo.en_stock(esp.movies))', 'Deja la tabla como la dejó <code>reco pgvector</code>.')]),
       ('def logq', [('top = set', 'Las 100 películas con más positivos en el entrenamiento.'),
                     ('parte = np.mean', 'Qué fracción de cada lista cae en ese grupo, en promedio.'),
                     ('distintas = len', 'Cuántas películas distintas aparecen en alguna lista: la cobertura del catálogo.'),
                     ('ESCENARIOS =', 'Un nombre por falla; cualquier otro argumento imprime el uso.')])]))
add(fail(1, 'un índice que no se rehízo', '<code>uv run python fallas.py viejo</code>.',
         'Dos líneas. La primera, <code>viejo, solo lo del entrenamiento</code>, termina en <code>positivos de películas nuevas encontrados: 0 de …</code>: ese 0 es seguro, porque ni el índice ni el relleno tienen esas películas. La segunda, <code>rehecho, todo el catálogo</code>, tiene más vectores y puede encontrar alguna; anota cuántas y compara los dos recall@100.',
         f'Un índice congelado no se equivoca: simplemente no puede devolver lo que no tiene, y ninguna métrica de servicio lo avisa. La torre de ítem le da vector a una película nueva por sus géneros, pero solo sirve si alguien la mete al índice (<a href="{M45}#frescura-indice">M45</a>). Es lo que hace el <code>POST /v1/peliculas</code> del paso 8.',
         'No hay nada que deshacer: no guarda nada.',
         before='la partición y el modelo en modo global: <code>uv run reco partir --modo global</code> y <code>uv run reco entrenar --modo global</code>.'))
add(fail(2, 'un filtro que deja pasar muy poco', '<code>uv run python fallas.py filtro</code>.',
         'Primero <code>pasan el filtro … de … películas (2 % con stock)</code>. Después dos líneas de FAISS. Con <code>HNSW y filtrar después</code>, <code>devuelve</code> queda cerca de 2 de 100: la cuenta es el 2&#8239;% de 100, porque el stock se sortea sin mirar los gustos. Con <code>HNSW filtrando durante</code>, devuelve muchas más, y su recall contra la exacta filtrada es más alto. Si la base está arriba, dos líneas de pgvector: con <code>iterative_scan off</code>, si el plan usa el índice, devuelve una fracción de <code>ef_search</code>; con <code>relaxed_order</code>, sigue recorriendo hasta juntar más.',
         f'Filtrar después parece correcto y devuelve listas casi vacías justo cuando el filtro importa: en una tienda que remata lo último que le queda, o con un filtro por país. El ranking que viene después no puede ordenar lo que no le llegó (<a href="{M45}#filtros">M45</a>).',
         'El escenario deja la tabla de pgvector con el stock normal. Si se corta a mitad, <code>uv run reco pgvector</code> la rehace.'))
add(fail(3, 'entrenar sin la corrección por frecuencia', '<code>uv run python fallas.py logq</code>.',
         'Dos líneas, una por modelo: <code>… % de cada lista sale de las 100 más populares; … películas distintas en todas las listas</code>. Por la cuenta de la figura ML04.7, lo esperable es que <code>torres-sin-logq</code> tenga menos parte de las populares: sin corrección, cada aparición como negativa las hunde. Si tus números dicen otra cosa, anótalo: con 610 personas y lotes de 512, los lotes repiten mucho las mismas películas.',
         f'La corrección no es un detalle de implementación: cambia qué películas llegan a ser candidatas. Sin ella, el modelo confunde "aparece mucho" con "no le gusta a nadie". Mira las dos filas en el informe: el recall@100 dice cuál de las dos acierta más, y esta falla dice a costa de qué (<a href="{M45}#entrenar-correccion">M45</a>).',
         'No hay nada que deshacer.',
         before='el modelo sin corrección, con <code>uv run reco entrenar --sin-logq</code> (paso 3).'))
add(fail(4, 'un k fuera de rango', '<code>curl -s -o /dev/null -w "%{http_code}\\n" "http://127.0.0.1:8000/v1/usuarios/1/candidatos?k=501"</code>.',
         '<code>422</code>. Con <code>k=500</code>, <code>200</code>.',
         'La búsqueda pide <code>k</code> más todo lo que la persona vio. Sin el tope, una request con <code>k=1000000</code> haría que FAISS reserve dos arreglos de un millón por fila: la validación es la primera defensa contra un pedido caro.',
         'No hay nada que deshacer.'))

add('<h3 id="comprueba-informe">El informe, leído con sus intervalos</h3>\n')
add(step_map('informe dinforme', 'El CSV del paso 7 y las tablas de los pasos 5 y 6.', 'Un modelo y un índice elegidos para la API, con su razón.',
             'Sabes si las torres le ganan a lo popular y cuánto cuesta cada índice.', f'<a href="{ML1}#ae-pareada">La diferencia pareada</a>', 'unos 20 min'))
add('<p>Abre <code>datos/informe/por-usuario-torres-k100.csv</code> y llena esta tabla con tus números. No hay valores de referencia: no se corrió en ninguna máquina para escribir esta guía.</p>\n')
add(table(['Variante', 'recall@100 [intervalo]', 'Diferencia contra el conteo [intervalo]', 'Cobertura', 'Qué dice'], [
    ['azar', '', '', '', 'El piso: del orden de 100 dividido por el catálogo.'],
    ['conteo', '', '+0.0000 [+0.0000, +0.0000]', '', 'La línea base; si esta fila no da cero, el orden de usuarios está mal.'],
    ['torres exacta', '', '', '', 'El modelo sin error de índice. Si el intervalo queda entero arriba de cero, le gana al conteo.'],
    ['torres-sin-logq exacta', '', '', '', 'Lo que hace la corrección. Léela con la falla 3.'],
    ['torres-texto exacta, si lo hiciste', '', '', '', 'Lo que le suma el título a los géneros.'],
    ['torres hnsw', '', '', '', 'Lo que cuesta HNSW: compárala con la fila exacta.'],
    ['torres ivfpq', '', '', '', 'Lo que cuesta comprimir a 16 bytes.'],
]))
add('<p>Y una tabla de costo, con lo que imprimieron <code>reco indexar</code> y <code>reco pgvector</code>:</p>\n')
add(table(['Índice', 'recall contra la exacta', 'MB', 'p50 ms', 'p99 ms', 'Segundos de construcción'], [
    ['exacta (FAISS)', '1.0', '', '', '', ''],
    ['HNSW (FAISS)', '', '', '', '', ''],
    ['IVF-PQ (FAISS)', '', '', '', '', ''],
    ['HNSW (pgvector, ef_search 128)', '', 'no lo mide', '', '', ''],
]))
add('<p>Tres lecturas. Primero, separa el modelo del índice: la diferencia entre <code>torres exacta</code> y el conteo es lo que aporta el modelo; la diferencia entre <code>torres exacta</code> y <code>torres hnsw</code> es lo que cuesta buscar aproximado. Si la segunda queda dentro del intervalo, HNSW es gratis con estos datos. Segundo, la cobertura: un modelo que gana con la cobertura del conteo devuelve lo popular con otro nombre. Tercero, la tabla de costo: con unas 9 000 películas, la exacta probablemente tarda poco, y eso está bien; la cuenta de <a href="#limitaciones-costo">Limitaciones</a> dice desde qué tamaño deja de alcanzar.</p>\n')
add(callout('tradeoff', 'Lo que el informe no mide', '<p>El recall@100 dice si lo que la persona vio después está entre los candidatos. No dice en qué orden lo vería: eso es trabajo del ranking, que es <a href="../modules/m46-ranking.html">M46</a> y la guía ML05. Un generador de candidatos con buen recall y un orden malo está bien; uno con mal recall no tiene arreglo después.</p>'))

# ---------------------------------------------------------------- limitaciones
add('<h2 id="limitaciones">Limitaciones</h2>\n')
add('<ul>\n<li><b>Lo que no hace.</b> No ordena: devuelve candidatos por producto interno, y la lista final necesita un ranking con más señales. No usa contexto (la hora, el dispositivo, la sesión). El stock es un sorteo con semilla, no un inventario. La historia de una persona es la del entrenamiento: lo que vea mientras la API está arriba no cambia su vector hasta el próximo entrenamiento.</li>\n'
    '<li><b>Dónde se rompe.</b> Con un catálogo chico, los índices aproximados no se ganan su complejidad: la exacta alcanza. IVF-PQ entrena sus centroides con pocas películas y puede perder recall de más. Un filtro muy selectivo deja al HNSW con pocos vecinos válidos en el recorrido, y devuelve menos de k. Las películas que agrega el <code>POST</code> se pierden al reiniciar.</li>\n'
    '<li><b>Riesgos que quedan.</b> La API no tiene autenticación y escucha solo en <code>127.0.0.1</code>. <code>POST /v1/peliculas</code> deja que cualquiera meta vectores al índice: en producción es una ruta interna, detrás del sistema de catálogo, y no algo que se expone. Los vectores de las personas resumen sus gustos: un <code>.npz</code> filtrado dice qué vio la gente, aunque no tenga nombres. El <code>.pt</code> se carga con <code>weights_only=True</code>; un pickle cargado sin eso ejecuta código.</li>\n'
    '<li><b>El modelo y el índice, desincronizados.</b> Si reentrenas y no reindexas, la API carga el vector nuevo de cada persona contra los vectores viejos de las películas, que viven en otro espacio: los candidatos salen sin sentido y nada falla. La <code>version</code> de la respuesta dice el modelo y el índice, no si son de la misma corrida.</li>\n</ul>\n')
add('<h3 id="limitaciones-costo">Costo y latencia, con la cuenta a mano</h3>\n')
add('<p>Supuesto: V tiene como mucho una fila por película de MovieLens small, 9 742, con 64 dimensiones en float32. El número real lo imprime <code>reco indexar</code> en la columna <code>vectores</code>. Las cuentas de HNSW e IVF-PQ siguen la estructura que documenta FAISS y son aproximadas.</p>\n')
add(table(['Qué', 'Cuenta', 'Resultado'], [
    ['V, como mucho', '9 742 × 64 × 4 B', '2 493 952 B, unos 2.5 MB'],
    ['La búsqueda exacta de una persona', '9 742 × 64 multiplicaciones y sumas', '623 488'],
    ['Los enlaces del piso 0 de HNSW', '9 742 × 2 · 32 vecinos × 4 B', '2 493 952 B: el grafo pesa lo mismo que los vectores'],
    ['IVF-PQ: los códigos y los ids', '9 742 × (16 B + 8 B)', '233 808 B'],
    ['IVF-PQ: los centroides', '64 × 64 × 4 B + 16 × 256 × 4 × 4 B', '16 384 B + 65 536 B = 81 920 B'],
    ['La matriz de logits de un lote', '512 × 512 × 64 multiplicaciones y sumas', '16 777 216 por lote, más el doble en el gradiente'],
    ['Un catálogo de 10 millones, exacta', '10 000 000 × 64 × 4 B; 10 000 000 × 64 por consulta', '2.56 GB y 640 millones de operaciones por persona'],
], right=(2,)))
add('<p>La última fila es la razón de esta guía: con 10 millones de ítems, la exacta lee 2.56 GB por consulta, y a 10 GB/s de memoria eso son 256 ms solo en leer, contra un presupuesto de unos 25 ms para toda la etapa (<a href="../modules/m42-ml-system-design.html#numeros">M42</a>). No hay costo de API ni de GPU: todo corre en la CPU de tu máquina, y Ollama, si lo usas, también es local.</p>\n')
add('<h3 id="limitaciones-produccion">Qué cambia en producción</h3>\n')
add('<ul>\n<li>El entrenamiento corre por lotes sobre una ventana de eventos, y el modelo y el índice salen juntos con la misma versión. La API los cambia a la vez, con un puntero, cuando los dos están enteros.</li>\n'
    '<li>El vector de la persona se calcula en el momento con lo que hizo en la sesión, pasando su historia por la torre de usuario, en lugar de leerlo de una tabla.</li>\n'
    '<li>El índice vive en un servicio propio (o en pgvector, si el catálogo entra), con réplicas, y recibe las películas nuevas desde el catálogo por una cola, no por un <code>POST</code> público.</li>\n'
    '<li>Hay varias fuentes de candidatos: las torres, lo popular, comprados juntos (ML02), lo nuevo. Se juntan y se deduplican antes del ranking (<a href="../modules/m46-ranking.html">M46</a>).</li>\n'
    '<li>El recall contra la exacta se mide todo el tiempo con una muestra de consultas, como una alerta: si el índice se degrada, nadie lo ve en los errores.</li>\n</ul>\n')

# ---------------------------------------------------------------- repositorio y conectar
add(repo_box('ml04', 'Sube el proyecto a un repositorio propio, por ejemplo <code>ml04-dos-torres</code>, y pega aquí el enlace. Revisa con <code>git status</code> que <code>datos/</code> no aparezca: la licencia de MovieLens no permite redistribuir el conjunto, y los vectores lo resumen.', [
    ('herramientas', '<code>uv sync</code> instaló el proyecto con <code>torch==2.15.0</code> y <code>faiss-cpu==1.16.0</code>.'),
    ('laboratorio', 'Copiaste el laboratorio y <code>reco --help</code> lista once comandos.'),
    ('entrenar', '<code>reco entrenar</code> guardó <code>torres</code> y <code>torres-sin-logq</code>, y anotaste los segundos y la curva.'),
    ('indices', '<code>reco indexar</code> guardó los tres índices y anotaste su recall, su memoria y su latencia.'),
    ('pgvector', '<code>reco pgvector</code> midió el HNSW de PostgreSQL con tres valores de <code>ef_search</code>.'),
    ('pruebas', '<code>uv run pytest</code> dice <code>34 passed</code>.'),
    ('informe', 'Llenaste las dos tablas del informe y sabes qué modelo e índice sirves y por qué.'),
    ('api', 'La API devolvió candidatos con y sin filtro, y recibió una película nueva.'),
    ('fallas', 'Provocaste las cuatro fallas y viste su síntoma.'),
]))
add(connect([
    ('ML00, el laboratorio', f'Las métricas, la partición y el evaluador, sin cambios; aquí con k = 100. <a href="{ML0}">ML00</a>.'),
    ('ML01, la línea base', f'El conteo es la fila de referencia, el relleno y la respuesta para quien no tiene vector; el bootstrap da los intervalos. <a href="{ML1}">ML01</a>.'),
    ('ML03, «para ti»', f'La misma idea, un vector por persona y otro por película, aprendida de otra forma. El fold-in de ML03 calcula a una persona nueva con V fija; la torre de ítem de esta guía calcula una película nueva sin reentrenar. <a href="{ML3}#ae-foldin">ML03</a>.'),
    ('IA05, preguntas a la documentación', f'Los embeddings de texto con Ollama y un índice HNSW, con documentos en lugar de películas. <a href="{IA5}#ae-hnsw">IA05</a>.'),
    ('M45, recuperación a escala', f'Las dos torres, los negativos del lote, la corrección, los filtros y los tres índices, con las cuentas a escala. <a href="{M45}#two-tower">M45</a>, <a href="{M45}#hnsw">HNSW</a>, <a href="{M45}#pq">PQ</a> y <a href="{M45}#filtros">filtros</a>, y los términos <a href="../glosario.html#t-two-tower">dos torres</a> y <a href="../glosario.html#t-hnsw">HNSW</a> en el glosario.'),
]))

# ---------------------------------------------------------------- anexo
add('<h2 id="anexo-laboratorio">Anexo: el laboratorio por dentro</h2>\n')
add(f'<p>Los módulos y las pruebas de ML00 y ML01 que usa esta guía, sin cambios, para copiarlos. El recorrido de cada uno, línea por línea, está en la guía de donde viene, y cada archivo enlaza a él. Vuelve al <a href="#paso-laboratorio">paso 1</a> cuando los tengas.</p>\n')
LAB = [
    ('anexo-datos', 'Los datos: descargar y convertir', [
        ('reco/descargar.py', 'Baja MovieLens small de GroupLens y comprueba su MD5.', '<code>reco descargar</code>.', 'La URL de <code>config.py</code>.', 'El zip y los CSV en <code>datos/crudo/</code>.', 'laboratorio crudo grouplens', ML0, 'paso-descargar'),
        ('reco/convertir.py', 'Pasa los CSV a Parquet con tipos y nombres en español.', '<code>reco convertir</code>.', 'Los CSV de <code>datos/crudo/</code>.', '<code>ratings.parquet</code> y <code>peliculas.parquet</code>.', 'laboratorio parquet', ML0, 'paso-convertir')]),
    ('anexo-particion', 'La partición', [
        ('reco/partir.py', 'Separa entrenamiento y prueba por tiempo, global o por usuario.', '<code>reco partir</code> y todos los pasos, con <code>partir.cargar</code>.', 'Las calificaciones en Parquet.', 'Dos Parquet por modo en <code>datos/particion/</code>.', 'laboratorio particion', ML0, 'paso-partir')]),
    ('anexo-medir', 'Medir: métricas, evaluador, azar e intervalos', [
        ('reco/metricas.py', 'Recall@k, NDCG@k y cobertura.', '<code>evaluar.py</code>.', 'Una lista y lo relevante.', 'Un número por usuario.', 'laboratorio', ML0, 'paso-metricas'),
        ('reco/evaluar.py', 'Mide un recomendador usuario por usuario.', '<code>informe.py</code> y <code>fallas.py</code>.', 'Un recomendador, el entrenamiento y la prueba.', 'Una fila por usuario.', 'laboratorio', ML0, 'paso-evaluar'),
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
