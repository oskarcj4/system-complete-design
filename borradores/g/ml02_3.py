# ML02, parte 3: viaje, decisiones, cómo comprobar, limitaciones, repositorio, conectar y anexo.

# ---------------------------------------------------------------- viaje
add('<h2 id="viaje">El viaje de un dato</h2>\n')
add('<p>Un positivo de una persona, de la noche en que se calcula a la página de una película al día siguiente. Arriba, el cálculo; abajo, dos requests: una con Redis y otra con Redis caído.</p>\n')
add(figure(seq('fml02q', 'El viaje de un positivo hasta la página de una película',
               'Tu terminal corre reco vecinos, que lee el entrenamiento, calcula MᵀM, mide y guarda el Parquet. reco publicar lee el Parquet y manda un SET por película a Redis. '
               'Después curl pide las vecinas de la película 1; la API lee el Parquet la primera vez, hace GET en Redis y responde con fuente redis. '
               'Con Redis caído, el GET falla a los 200 ms y la API responde desde memoria con redis caido.',
               [('t', 'terminal'), ('v', 'vecinos.py'), ('d', 'datos/'), ('r', 'Redis'), ('a', 'api.py'), ('c', 'curl')],
               [('t', 'v', 'reco vecinos', 'req'), ('v', 'd', 'lee train.parquet', 'req'), ('v', 'v', 'MᵀM, medir, top 50', 'req'),
                ('v', 'd', 'coseno-s3.parquet', 'res'), ('t', 'r', 'reco publicar: SET cj:versión:id', 'async'),
                ('cut', 'al día siguiente'),
                ('c', 'a', 'GET /v1/items/1/comprados-juntos', 'req'), ('a', 'd', 'Parquet, la primera vez', 'req'),
                ('a', 'r', 'GET cj:coseno-s3-…:1', 'req'), ('r', 'a', 'la lista en JSON', 'res'), ('a', 'c', '200, fuente redis', 'res'),
                ('cut', 'Redis se cae'),
                ('c', 'a', 'GET /v1/items/1/comprados-juntos', 'req'), ('a', 'r', 'GET, sin respuesta en 200 ms', 'fail'),
                ('a', 'c', '200, fuente memoria, redis caido', 'res')]),
              '<b>Figura ML02.10.</b> El viaje completo. Entre el cálculo y el servicio solo viaja un Parquet, y entre <code>publicar</code> y la API, una clave con versión.'))
add(table(['Paso', 'De → a', 'Qué viaja', 'Dónde queda'], [
    ['1', 'tu terminal → <code>vecinos.py</code>', 'el comando, con medida y soporte', 'en ningún lado: es un proceso que termina'],
    ['2', '<code>datos/</code> → <code>vecinos.py</code>', 'el entrenamiento por usuario', '<code>datos/particion/por-usuario/train.parquet</code>'],
    ['3', 'dentro de <code>vecinos.py</code>', 'M, C, los pares medidos y el top 50', 'en memoria, mientras dura el comando'],
    ['4', '<code>vecinos.py</code> → <code>datos/</code>', 'las vecinas: película, vecina, juntos, puntaje', '<code>datos/vecinas/por-usuario/coseno-s3.parquet</code>'],
    ['5', '<code>publicar.py</code> → Redis', 'un JSON por película, con títulos', 'la memoria de Redis, sin TTL, bajo <code>cj:&lt;versión&gt;:&lt;id&gt;</code>'],
    ['6', 'curl → <code>api.py</code>', 'el id y <code>k</code>', 'la request; nada se guarda'],
    ['7', '<code>api.py</code> → Redis', 'un <code>GET</code> de la clave', 'si Redis no contesta, la tabla en memoria de la API'],
    ['8', '<code>api.py</code> → curl', 'las primeras k vecinas, la fuente y la versión', 'en la pantalla de quien pidió'],
]))

# ---------------------------------------------------------------- decisiones
add('<h2 id="decisiones">Decisiones guiadas</h2>\n')
add('<p>Ocho decisiones de diseño de esta guía, en el orden en que aparecen. Cada una tiene su explicación y el enlace a la sección que la desarrolla.</p>\n')
add(predict('ml02-comprados-juntos'))

# ---------------------------------------------------------------- comprueba
add('<h2 id="comprueba">Cómo comprobar que funciona</h2>\n')
add('<h3 id="comprueba-pruebas">Las pruebas, con ejemplos resueltos a mano</h3>\n')
add(step_map('tests', 'El código de los pasos 2, 3 y 5.', 'Catorce pruebas nuevas en verde, más las dieciséis del laboratorio.',
             'Cada cuenta de Antes de empezar queda fijada en una prueba.', '<a href="#ae-coocurrencia">El juguete</a>', 'unos 25 min'))
add('<p>Las pruebas nuevas usan el juguete de la <a href="#ae-itemitem">figura ML02.3</a>: cuatro usuarios, cuatro películas, cuentas que se hacen con lápiz. Ninguna lee <code>datos/</code>, sale a la red o toca Redis.</p>\n')
add(W('python', 'tests/test_vecinos.py', 'Comprueba la co-ocurrencia, las cuatro medidas, el soporte y el top-k con el juguete.', '<code>uv run pytest</code>.',
      'El juguete, armado en la prueba.', 'Seis pruebas en verde o el valor que no coincide.', 'tests vecinos',
      ['Armar el juguete como un entrenamiento, con una calificación baja que no debe contar.', 'Comprobar C y n contra la figura ML02.4.',
       'Comprobar los cosenos, Jaccard y el lift contra la figura ML02.5.', 'Comprobar que el soporte 2 deja solo los pares con dos usuarios, el orden del top-k y el error de una medida desconocida.'],
      [('import math', [('VIERON =', 'El juguete: de cada película, quién le dio positivo.'),
                        ('filas.append((1, 30, 2.0))', 'u1 le dio 2.0 a C: no es positivo, y si contara, C tendría tres positivos en lugar de dos.')]),
       ('def pares', [('def pares', 'Una ayuda: el puntaje de cada par por ids, para escribir <code>p[(10, 20)]</code>.'),
                      ('def test_la_coocurrencia', 'La figura ML02.4, con la diagonal en cero.')]),
       ('def test_los_cosenos', [('def test_los_cosenos', 'Las cuatro cuentas de la tabla, la simetría y que B y D no son vecinas.')]),
       ('def test_jaccard', [('def test_jaccard', 'Jaccard de AB y dos lift: el de AB, menor que 1, y el de AD, mayor.'),
                             ('def test_el_soporte', 'Con soporte 2 sobreviven AB y BC, en los dos sentidos.')]),
       ('def test_top_k', [('def test_top_k', 'Con k = 2, A se queda con B y D: C queda afuera por su coseno más bajo.'),
                           ('def test_medida_desconocida', 'Pearson no está entre las cuatro.')])]))
add(W('python', 'tests/test_comprados.py', 'Comprueba la suma de vecinas, el relleno y las semillas.', '<code>uv run pytest</code>.',
      'Una tabla de cosenos escrita a mano.', 'Cuatro pruebas en verde.', 'tests comprados',
      ['Escribir los cuatro cosenos del juguete como tabla de vecinas, en los dos sentidos.', 'Comprobar la lista de quien eligió A y C.',
       'Comprobar que sin semillas la lista sale vacía y el relleno la completa sin repetir.', 'Comprobar que las semillas usan el umbral.'],
      [('import pandas', [('COSENOS =', 'Los cosenos de la figura ML02.5, redondeados: las cuentas de la figura ML02.8 dan exactas.')]),
       ('def test_suma', [('def test_suma', 'La figura ML02.8: B con 1.483 y D con 0.577.'), ('def test_sin_semillas', 'Un usuario sin positivos: vacía sin relleno, llena con él.')]),
       ('def test_el_relleno', [('def test_el_relleno', 'Quien eligió D recibe A por vecina y B por relleno; el relleno recibió D y A como vistos.'),
                                ('def test_positivos_de', 'El 3.5 no es positivo.')])]))
add(W('python', 'tests/test_api.py', 'Comprueba la API con una caché falsa y datos de juguete.', '<code>uv run pytest</code>.',
      'Un diccionario en lugar de Redis.', 'Cuatro pruebas en verde.', 'tests api',
      ['Escribir una caché falsa que se puede marcar como caída.', 'Reemplazar los datos y la caché de la app con <code>dependency_overrides</code>.',
       'Comprobar memoria y después Redis, el 404, el 422, la lista vacía y la respuesta sin Redis.'],
      [('import pandas', [('class CacheFalsa', 'La misma interfaz que <code>Cache</code>: <code>leer</code> devuelve la lista y si Redis contestó.'),
                          ('def guardar', 'Cuenta las escrituras, para comprobar que la API escribe una sola vez.')]),
       ('def datos_juguete', [('def datos_juguete', 'Tres filas de vecinas y cuatro películas: la 40 existe pero no tiene vecinas.'),
                              ('dependency_overrides.update', 'La app usa estas dos funciones en lugar de leer el disco y conectarse a Redis.'),
                              ('assert cache.escrituras == 1', 'La primera vez escribe; la segunda solo lee.')]),
       ('def test_pelicula', [('def test_pelicula', 'Existe sin vecinas: 200 vacío. No existe: 404.'), ('def test_k_fuera', 'k = 0 y k = 51: 422.'),
                              ('def test_sin_redis', 'Con la caché caída, responde igual, desde memoria.')])]))
add(try_('uv run pytest -q', '<code>30 passed</code>: seis de <code>test_vecinos.py</code>, cuatro de <code>test_comprados.py</code>, cuatro de <code>test_api.py</code> y las dieciséis del laboratorio.'))

add('<h3 id="comprueba-fallas">Las fallas, a propósito</h3>\n')
add(step_map('fallas informe redis api', 'Todo lo de los seis pasos.', 'Cinco fallas vistas, cada una con su síntoma.',
             'Sabes cómo se ve cada error antes de que te pase sin querer.', f'<a href="{ML0}#ae-particion">La fuga del futuro</a>', 'unos 40 min'))
add('<p>Las dos fallas de datos están en <code>fallas.py</code>; las otras tres se provocan con un comando.</p>\n')
add(W('python', 'fallas.py', 'Provoca la fuga y muestra los pares raros que sube el lift sin soporte.', '<code>uv run python fallas.py fuga</code> o <code>raras</code>.',
      'El nombre del escenario.', 'Dos tablas y una comparación, o diez pares por soporte.', 'fallas',
      ['Con fuga: correr el informe honesto y el que calcula las vecinas con la prueba, y comparar el NDCG de cada variante.',
       'Con raras: calcular el lift con soporte 1 y con el soporte mínimo, mostrar los diez pares más altos y contar los de un solo usuario.'],
      [('"""', [('def fuga', 'Dos informes sin guardar CSV, para no confundirlos con los del paso 4.'), ('zip(honesto', 'La media de cada variante, honesta y con fuga, lado a lado.')]),
       ('def raras', [('for soporte in (1', 'Primero sin filtro y después con el soporte de <code>config.py</code>.'),
                      ('arriba =', 'Los diez pares con el lift más alto de toda la tabla.'),
                      ("(tabla['juntos'] == 1)", 'Cuántos pares descansan en una sola persona.'),
                      ('ESCENARIOS =', 'Un nombre por falla; cualquier otro argumento imprime el uso.')])]))
add(fail(1, 'la fuga del futuro', '<code>uv run python fallas.py fuga</code>.',
         'Las variantes que usan vecinas (coseno, Jaccard, lift) suben con fuga, porque las vecinas conocen pares que solo aparecen en la prueba. El azar y el conteo no cambian: no usan <code>base</code>.',
         'Una métrica con fuga es la que hace que un modelo «gane» offline y pierda en producción (<a href="../modules/m43-datos-recomendacion.html#fugas">M43</a>). Ver cuánto sube aquí te dice cuánto mentiría el informe.',
         'No hay nada que deshacer: no guarda CSV.'))
add(fail(2, 'pares raros sin soporte', '<code>uv run python fallas.py raras</code>.',
         'Con soporte 1, los diez pares más altos tienen <code>juntos 1</code> y lift altísimo; el máximo posible es 610, el número de usuarios del conjunto, cuando una persona es la única que vio las dos películas. Con soporte 3, los pares tienen más usuarios en común y lift más bajo.',
         'Una lista de «comprados juntos» que muestra dos películas que vio una persona es ruido que parece señal. Es la <a href="#ae-soporte">figura ML02.6</a> con datos reales.',
         'No hay nada que deshacer.'))
add(fail(3, 'Redis se cae con la API arriba', '<code>docker compose stop redis</code> y después <code>curl -s "http://127.0.0.1:8000/v1/items/1/comprados-juntos?k=3"</code>.',
         'La respuesta llega con <code>"fuente":"memoria"</code> y <code>"redis":"caido"</code>, y las mismas vecinas. <code>/salud</code> dice <code>"redis":"caido"</code>. El <code>ms</code> sube: incluye los 200 ms del timeout.',
         'La caché es una optimización, no una dependencia: si su caída tumbara la API, sería otro punto único de falla (<a href="../modules/m08-resiliencia.html">M08</a>).',
         'Deshazla con <code>docker compose start redis</code> y <code>uv run reco publicar</code>: un Redis sin <code>--save</code> vuelve vacío.',
         before='la API corriendo con <code>reco servir</code> y las listas publicadas.'))
add(fail(4, 'recalcular deja claves viejas', 'Corre <code>uv run reco vecinos --medida coseno</code>, reinicia <code>reco servir</code> y corre <code>uv run reco publicar</code>. Después, <code>docker compose exec redis redis-cli dbsize</code>.',
         '<code>dbsize</code> casi se duplica: la versión nueva tiene otra hora y otras claves, y las viejas siguen ahí, sin TTL. La API ya lee solo las nuevas. Si no reinicias la API, sigue con la versión vieja: <code>datos()</code> está en <code>lru_cache</code>.',
         'Versionar evita mezclar dos cálculos, pero alguien tiene que borrar lo viejo; con <code>maxmemory</code> y <code>noeviction</code>, tres o cuatro recálculos sin limpiar terminan en el <code>OOM</code> del paso 6.',
         'Bórralas con <code>docker compose exec redis redis-cli --scan --pattern "cj:*"</code> para verlas, y <code>docker compose exec redis redis-cli flushdb</code> para empezar de cero; después, <code>reco publicar</code>. <code>flushdb</code> borra todo el Redis de este proyecto, y no tiene vuelta atrás.'))
add(fail(5, 'un k fuera de rango', '<code>curl -s -o /dev/null -w "%{http_code}\\n" "http://127.0.0.1:8000/v1/items/1/comprados-juntos?k=51"</code>.',
         '<code>422</code>. Con <code>k=50</code>, <code>200</code>.',
         'La API solo tiene 50 vecinas por película. Un 200 con 50 cuando pediste 51 dejaría al cliente creyendo que recibió lo que pidió.',
         'No hay nada que deshacer.'))

add('<h3 id="comprueba-informe">El informe, leído con sus intervalos</h3>\n')
add(step_map('informe dinforme', 'El CSV del paso 4.', 'Una medida elegida para la API, con su razón.', 'Sabes si comprados juntos le gana a lo popular, y en qué.', f'<a href="{ML1}#ae-pareada">La diferencia pareada</a>', 'unos 15 min'))
add('<p>Abre <code>datos/informe/por-usuario-k10-s3.csv</code> y llena esta tabla con tus números. No hay valores de referencia: no se corrió en ninguna máquina para escribir esta guía.</p>\n')
add(table(['Variante', 'NDCG@10 [intervalo]', 'ndcg_vs_conteo [intervalo]', 'Cobertura', 'Qué dice'], [
    ['azar', '', '', '', 'El piso: todo lo demás tiene que estar muy por encima.'],
    ['conteo', '', '+0.0000 [+0.0000, +0.0000]', '', 'La línea base; si esta fila no da cero, el orden de usuarios está mal.'],
    ['coseno', '', '', '', 'Si el intervalo queda entero arriba de cero, le gana al conteo.'],
    ['jaccard', '', '', '', 'Suele parecerse al coseno.'],
    ['lift', '', '', '', 'Con soporte 3.'],
    ['lift-sin-soporte', '', '', '', 'Lo que cuesta no filtrar: compáralo con la fila de arriba.'],
]))
add('<p>Tres lecturas. Primero, el intervalo de la diferencia: si cruza el cero, la medida y el conteo empatan con estos usuarios, aunque una media sea más alta. Segundo, la cobertura: comprados juntos recomienda muchas más películas que lo popular, que siempre muestra las mismas; si el NDCG empata y la cobertura sube, ya es una razón para usarlo en la página de una película. Tercero, la medida de la API: si el coseno no es la mejor fila, cambia <code>RECO_MEDIDA</code> y vuelve a correr <code>reco vecinos</code> y <code>reco publicar</code>.</p>\n')
add(callout('tradeoff', 'Lo que el informe no mide', '<p>El laboratorio mide listas por usuario, armadas con todas sus semillas. La página de una película usa una sola semilla: la película que estás viendo. Es otra pregunta, y la respuesta honesta es una prueba A/B (M50), no esta tabla. Lo que esta tabla sí dice es si las vecinas tienen información que lo popular no tiene.</p>'))

# ---------------------------------------------------------------- limitaciones
add('<h2 id="limitaciones">Limitaciones</h2>\n')
add('<ul>\n<li><b>Lo que no hace.</b> No aprende nada: cuenta. No sabe que dos secuelas son parecidas si nadie las vio juntas, y una película nueva no tiene vecinas hasta que acumula usuarios (el arranque en frío de <a href="../modules/m44-modelos-clasicos.html#item-item">M44</a>). Los modelos de ML03 en adelante atacan eso.</li>\n'
    '<li><b>Dónde se rompe.</b> El costo de MᵀM crece con la suma, por usuario, del cuadrado de sus positivos: un usuario con 2 000 positivos genera unos 4 millones de pares él solo. En MovieLens small es manejable; con un catálogo de millones, se recorta a los usuarios más activos o se muestrea.</li>\n'
    '<li><b>Riesgos que quedan.</b> Redis sin contraseña, solo en <code>127.0.0.1</code>; la API sin autenticación. Las claves viejas no se borran solas (falla 4). Las vecinas exponen qué vio la gente en conjunto: con soporte 1, un par puede describir a una sola persona, y el soporte es también una protección de privacidad.</li>\n'
    '<li><b>Lo popular se cuela.</b> Sumar vecinas de muchas semillas favorece lo que es vecino de todo; el coseno lo atenúa, no lo elimina.</li>\n</ul>\n')
add('<h3 id="limitaciones-costo">Costo y latencia, con la cuenta a mano</h3>\n')
add(table(['Qué', 'Cuenta', 'Resultado'], [
    ['C densa', '9 742 × 9 742 × 4 B', '379.6 MB'],
    ['Vecinas en pandas, como mucho', '9 742 × 50 × 28 B', '13.6 MB'],
    ['Vecinas en Redis, como mucho (supuesto: 90 B por vecina en JSON, con un título de 30 caracteres)', '9 742 × 50 × 90 B', '43.8 MB, dentro de los 128 MB'],
    ['Una request desde Redis', 'un <code>GET</code> y un <code>json.loads</code> de hasta 4.5 KB', 'lo mides en el paso 5'],
    ['Una request con Redis caído', 'el timeout de conexión antes de ir a memoria', 'como mucho 200 ms más'],
], right=(2,)))
add('<p>El cálculo corre una vez por noche y no tiene costo de API: es CPU de tu máquina. La memoria de Redis la imprime <code>publicar</code>; compárala con el supuesto de 43.8 MB y corrígelo con tu número.</p>\n')
add('<h3 id="limitaciones-produccion">Qué cambia en producción</h3>\n')
add('<ul>\n<li>El cálculo pasa a un trabajo por lotes (Spark o una base columnar) sobre los eventos de la última ventana, con decaimiento para que lo viejo pese menos, como el de ML01.</li>\n'
    '<li>Publicar escribe la versión nueva entera, cambia un puntero (<code>cj:actual</code>) en una operación y borra la vieja con un <code>UNLINK</code> por lotes: la API nunca ve media versión.</li>\n'
    '<li>Se filtra lo que el negocio no quiere mostrar (lo agotado, lo de otro país, lo de adultos) antes de servir, no en el cálculo.</li>\n'
    '<li>La medida y el soporte se eligen con una prueba A/B sobre clics y compras, no con el NDCG offline.</li>\n</ul>\n')

# ---------------------------------------------------------------- repositorio y conectar
add(repo_box('ml02', 'Sube el proyecto a un repositorio propio, por ejemplo <code>ml02-comprados-juntos</code>, y pega aquí el enlace. Revisa con <code>git status</code> que <code>datos/</code> no aparezca: la licencia de MovieLens no permite redistribuir el dataset. Marca cada comprobación cuando la veas.', [
    ('herramientas', '<code>uv sync</code> instaló el proyecto y <code>docker compose up -d --wait</code> dejó Redis sano.'),
    ('laboratorio', 'Copiaste el laboratorio y <code>reco --help</code> lista once comandos.'),
    ('vecinos', '<code>reco vecinos</code> guardó las cuatro medidas y anotaste filas, películas con vecinas y memoria.'),
    ('pruebas', '<code>uv run pytest</code> dice <code>30 passed</code>.'),
    ('informe', 'Llenaste la tabla del informe y sabes si alguna medida le gana al conteo.'),
    ('barrido', 'El barrido muestra cómo bajan las filas y las películas con vecinas al subir el soporte.'),
    ('api', 'La API respondió desde memoria, después desde Redis, y con Redis caído.'),
    ('fallas', 'Provocaste las cinco fallas y viste su síntoma.'),
]))
add(connect([
    ('ML00, el laboratorio', f'Las métricas, la partición y la matriz que esta guía usa sin cambios. <a href="{ML0}">ML00</a>.'),
    ('ML01, la línea base', f'El conteo es la fila de referencia y el relleno; la API repite su caché opcional. <a href="{ML1}">ML01</a>.'),
    ('M44, los modelos clásicos', f'El ítem a ítem, el coseno y Jaccard, con el mismo juguete. <a href="{M44}#item-item">M44</a>, y los términos <a href="../glosario.html#t-item-item">ítem a ítem</a> y <a href="../glosario.html#t-lift">lift</a> en el glosario.'),
    ('M04, la caché', f'Cache-aside contra calcular antes, y por qué una caché no puede ser un punto único de falla. <a href="{M04}#patrones">M04</a>.'),
]))

# ---------------------------------------------------------------- anexo
add('<h2 id="anexo-laboratorio">Anexo: el laboratorio por dentro</h2>\n')
add(f'<p>Los módulos y las pruebas de ML00 y ML01 que usa esta guía, sin cambios, para copiarlos. El recorrido de cada uno, línea por línea, está en la guía de donde viene, y cada archivo enlaza a él. Vuelve al <a href="#paso-laboratorio">paso 1</a> cuando los tengas.</p>\n')
LAB = [
    ('anexo-datos', 'Los datos: descargar y convertir', [
        ('reco/descargar.py', 'Baja MovieLens small de GroupLens y comprueba su MD5.', '<code>reco descargar</code>.', 'La URL de <code>config.py</code>.', 'El zip y los CSV en <code>datos/crudo/</code>.', 'laboratorio crudo grouplens', ML0, 'paso-descargar'),
        ('reco/convertir.py', 'Pasa los CSV a Parquet con tipos y nombres en español.', '<code>reco convertir</code>.', 'Los CSV de <code>datos/crudo/</code>.', '<code>ratings.parquet</code> y <code>peliculas.parquet</code>.', 'laboratorio parquet', ML0, 'paso-convertir')]),
    ('anexo-particion', 'La partición y la matriz', [
        ('reco/partir.py', 'Separa entrenamiento y prueba por tiempo, global o por usuario.', '<code>reco partir</code> y todos los pasos, con <code>partir.cargar</code>.', 'Las calificaciones en Parquet.', 'Dos Parquet por modo en <code>datos/particion/</code>.', 'laboratorio particion', ML0, 'paso-partir'),
        ('reco/matriz.py', 'Arma la matriz de positivos en CSR.', '<code>vecinos.py</code> y <code>reco matriz</code>.', 'El entrenamiento.', 'M, los ids de usuarios y los de películas, ordenados.', 'laboratorio', ML0, 'paso-matriz')]),
    ('anexo-medir', 'Medir: métricas, evaluador, azar e intervalos', [
        ('reco/metricas.py', 'Recall@k, NDCG@k y cobertura.', '<code>evaluar.py</code>.', 'Una lista y lo relevante.', 'Un número por usuario.', 'laboratorio', ML0, 'paso-metricas'),
        ('reco/evaluar.py', 'Mide un recomendador usuario por usuario.', '<code>informe.py</code> y <code>barrido.py</code>.', 'Un recomendador, el entrenamiento y la prueba.', 'Una fila por usuario.', 'laboratorio', ML0, 'paso-evaluar'),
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
