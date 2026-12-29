# ML09, parte 3: viaje, decisiones, cómo comprobar, limitaciones, repositorio y conectar.

# ---------------------------------------------------------------- viaje
add('<h2 id="viaje">El viaje de un dato</h2>\n')
add('<p>Una persona le pone 5 estrellas a una película y, unos segundos después, vuelve a pedir su página.</p>\n')
add(figure(seq('fml09vj', 'El viaje de un voto hasta el siguiente feed',
               'curl manda el voto a la API, que lo publica en Redpanda y responde 202 cuando el broker confirma. El consumidor lo lee, lo aplica en Redis en una transacción y confirma el offset. '
               'En la siguiente request, la API lee de Redis el estado nuevo, puntúa con el ranker y devuelve la página.',
               [('c', 'curl'), ('a', 'API'), ('q', 'Redpanda'), ('k', 'consumidor'), ('r', 'Redis')],
               [('c', 'a', 'POST /v1/eventos', 'req'), ('a', 'q', 'mensaje, clave = persona', 'req'), ('q', 'a', 'confirmado', 'res'), ('a', 'c', '202', 'res'),
                ('k', 'q', 'leer', 'req'), ('k', 'r', 'MULTI: marca y efectos', 'req'), ('k', 'q', 'confirmar offset', 'async'),
                ('cut', 'unos segundos'), ('c', 'a', 'GET /v1/feed', 'req'), ('a', 'r', 'estado y candidatos', 'req'), ('r', 'a', 'ya con el voto', 'res'), ('a', 'c', '200, la página', 'res')]),
           '<b>Figura ML09.23.</b> Entre el 202 y el efecto hay un tramo asíncrono: la respuesta promete que el voto está escrito, no que ya se ve.'))
add(table(['Paso', 'De → a', 'Qué viaja', 'Dónde queda'], [
    ['1', 'curl → API', '<code>{user_id, movie_id, rating, event_id}</code>', 'En memoria.'],
    ['2', 'API → Redpanda', 'El mismo JSON, con la persona como clave', 'Tópico <code>eventos</code>, en disco.'],
    ['3', 'Redpanda → consumidor', 'El mensaje', 'Nada todavía.'],
    ['4', 'Consumidor → Redis', 'Una transacción', '<code>u:…</code>, <code>u:…:vistos</code>, <code>i:…</code>, <code>popular</code> y <code>evt:…</code>.'],
    ['5', 'API → Redis', 'Lecturas en pipeline', 'El estado dura hasta el próximo <code>cargar</code>.'],
    ['6', 'API → curl', 'La página y sus tiempos', 'El trace, en Jaeger.'],
]))

# ---------------------------------------------------------------- decisiones
add('<h2 id="decisiones">Las decisiones, guiadas</h2>\n')
add('<p>Ocho preguntas sobre lo que construiste. Contesta antes de abrir la explicación.</p>\n')
add('<div data-exercise="ml09-feed"></div>\n')

# ---------------------------------------------------------------- comprobar
add('<h2 id="comprueba">Cómo comprobar que funciona</h2>\n')
add('<h3 id="comprueba-pruebas">Las pruebas</h3>\n')
add('<p>24 pruebas sin Docker ni red: Redis es <code>fakeredis</code>, el ranker es una suma y el productor una lista. Comprueban el código, no el modelo: eso lo mide <code>feed evaluar</code>.</p>\n')
add(step_map('features candidatos api', 'El código de los diez pasos.', 'Un verde o la línea exacta que falla.', 'Puedes cambiar piezas sin miedo.', '<a href="#ae-degradar">Degradar</a>', 'unos 20 min'))

PRUEBAS = [
    ('tests/conftest.py', 'Los juguetes: cuatro películas, un Redis en memoria y un ranker falso.', 'pytest, antes de cada prueba.', 'Nada.', 'Las fixtures.',
     ['Definir películas y vecinos.', 'Reemplazar el modelo por una suma con demora opcional.', 'Llenar un Redis falso y armar el servicio.']),
    ('tests/test_features.py', 'Comprueba el estado y la fila, a mano.', '<code>uv run pytest</code>.', 'Estados de juguete.', 'Tres pruebas.',
     ['Un positivo y un no positivo.', 'El tope de recientes.', 'Los ocho valores de una fila.']),
    ('tests/test_candidatos.py', 'Comprueba las fuentes, los filtros y MMR.', '<code>uv run pytest</code>.', 'Vectores y listas pequeñas.', 'Seis pruebas.',
     ['Sumar cosenos y ordenar por coseno.', 'Unir y filtrar.', 'Hacer la cuenta de MMR a mano.']),
    ('tests/test_eventos.py', 'Comprueba la idempotencia y la validación.', '<code>uv run pytest</code>.', 'Eventos repetidos y rotos.', 'Tres pruebas.',
     ['Aplicar dos veces.', 'Un voto bajo.', 'Mensajes mal formados.']),
    ('tests/test_etapas.py', 'Comprueba el plazo, el corte y el cupo.', '<code>uv run pytest</code>.', 'Corrutinas lentas y un reloj falso.', 'Cinco pruebas.',
     ['La suma del presupuesto.', 'Un timeout y una etapa sin tiempo.', 'Abrir el corte y liberar el cupo.']),
    ('tests/test_servicio.py', 'Comprueba la request entera y el canary.', '<code>uv run pytest</code>.', 'El servicio de juguete.', 'Cinco pruebas.',
     ['El camino feliz.', 'Ranker lento, Redis caído y película retirada.', 'Que el grupo del canary no cambie.']),
    ('tests/test_api.py', 'Comprueba los 422, el 202 y el 503.', '<code>uv run pytest</code>.', 'Un productor falso.', 'Dos pruebas.',
     ['Parámetros fuera de rango.', 'Broker que confirma y broker que no.']),
]
for path, que, quien, entra, sale, pseudo in PRUEBAS:
    add(W('python', path, que, quien, entra, sale, 'features candidatos api', pseudo, [(rd(path).split('\n')[0], [])]))
add(try_('uv run pytest -q', '<code>24 passed</code>.'))
add(errs([('ModuleNotFoundError: No module named \'fakeredis\'', 'instala el grupo de desarrollo: <code>uv sync</code> lo trae por defecto; no uses <code>--no-dev</code>.')]))

add('<h3 id="comprueba-carga">La carga con k6</h3>\n')
add(figure(flow('fml09c0', 'Qué mide k6', 'k6 manda 50 requests por segundo durante un minuto y comprueba dos umbrales: el percentil 99 por debajo de 200 milisegundos y más del 99.9 por ciento de respuestas 200.',
                [('k6', '50 req/s, 60 s'), ('API', 'un proceso'), ('p(99)', '&lt; 200 ms'), ('200', '&gt; 99.9 %')]), '<b>Figura ML09.24.</b> La llegada es constante: si la API se atrasa, k6 no baja el ritmo.'))
add(W('javascript', 'carga.js', 'Carga la API y aplica los umbrales.', '<code>k6 run carga.js</code>.', 'La variable <code>API</code>, opcional.', 'Un resumen y código de salida distinto de 0 si no cumple.', 'clientes api',
      ['Definir el escenario de llegada constante.', 'Poner los dos umbrales.', 'Pedir feeds con personas repetidas y contar las degradadas.'],
      [('//', [('constant-arrival-rate', 'Llegadas fijas, no usuarios fijos.'), ("'http_req_duration'", 'El presupuesto, visto desde el cliente.'),
               ('Math.pow', 'Elevar al cubo concentra el tráfico en los ids bajos.'), ('degradadas.add', 'Un 200 degradado cumple el umbral y sigue siendo un problema: por eso se cuenta aparte.')])]))
add(try_('k6 run carga.js', 'Anota <code>p(99)</code> de <code>http_req_duration</code>, <code>checks</code> y <code>feed_degradadas</code>. Los números dependen de tu máquina. Si <code>feed_degradadas</code> no aparece, no hubo ninguna.'))

add('<h3 id="comprueba-fallas">Las fallas, a propósito</h3>\n')
add(figure(flow('fml09c1', 'Cuatro fallas', 'Redis caído, ranker lento, una película viral y un modelo malo en canary, cada una con su defensa.',
                [('Redis caído', 'lista local'), ('Ranker lento', 'orden popular'), ('Película viral', 'caché de 1 s'), ('Modelo malo', 'canary')]), '<b>Figura ML09.25.</b> Arriba la falla, abajo lo que la contiene.'))
add(W('python', 'fallas.py', 'Manda tandas de requests y resume qué respondió la API.', '<code>uv run python fallas.py medir</code>, <code>viral</code> o <code>canary</code>.', 'El nombre del escenario.', 'Fuentes, versiones, degradaciones y percentiles.', 'clientes api',
      ['Pedir con un tope de concurrencia.', 'Resumir cada tanda.', 'En viral, votar 200 veces la misma película entre dos tandas.'],
      [('"""', [('asyncio.Semaphore', 'No más de 8 a la vez, o 64 en la tanda viral.'), ('"degradadas"', 'La tabla que importa: etapa y motivo.'),
                ('for i in range(200)', '200 personas distintas, la misma película.'), ('610 if que', 'Una request por persona: así el reparto del canary se ve.')])]))

add('<h4 id="falla-redis">Redis caído</h4>\n')
add(figure(flow('fml09k1', 'Sin Redis', 'Las etapas que leen de Redis vencen su límite, el corte se abre tras cinco fallos y la respuesta sale de la lista guardada en el proceso.',
                [('Pausa', 'docker compose pause'), ('Timeouts', '5 seguidos'), ('Corte', 'abierto 5 s'), ('Respuesta', 'popular_local')]), '<b>Figura ML09.26.</b> Con el corte abierto no se espera a nadie.'))
add(fail(1, 'Redis no responde', '<code>docker compose pause redis</code> y después <code>uv run python fallas.py medir</code>.',
         'Todas las respuestas son 200. <code>fuente</code> es <code>popular_local</code>, salvo las primeras, que pueden salir de la lista popular guardada un segundo antes. En <code>degradadas</code> aparecen motivos <code>timeout</code> y, con el corte abierto, <code>corte</code>. El <code>total_ms</code> baja cuando el corte abre.',
         'Una dependencia caída no puede convertir cada request en una espera. El precio: la página deja de ser personal y puede incluir películas ya vistas.',
         '<b>Deshaz</b> con <code>docker compose unpause redis</code>.'))

add('<h4 id="falla-ranker">Ranker lento</h4>\n')
add(figure(flow('fml09k2', 'El ranker tarda 150 ms', 'El límite del ranker es 80 milisegundos: la request lo abandona, el hilo sigue hasta los 150 y, con los cuatro ocupados, las siguientes reciben sin_cupo.',
                [('Ranker', '150 ms'), ('Límite', '80 ms'), ('Cupo', '4 hilos'), ('Respuesta', 'orden popular')]), '<b>Figura ML09.27.</b> Cuatro hilos ocupados 150&#8239;ms dan como mucho unas 27 puntuaciones por segundo.'))
add(fail(2, 'el ranker no llega', 'Detén la API y arráncala con <code>FEED_RANKER_DEMORA_MS=150 uv run feed servir</code>; en otra terminal, <code>k6 run carga.js</code>.',
         '<code>feed_degradadas</code> cuenta casi todas las respuestas. En <code>/salud</code> aparecen <code>degradada:ranker:timeout</code> y <code>degradada:ranker:sin_cupo</code>. El p99 sigue por debajo de 200&#8239;ms si el resto de las etapas va bien.',
         'El ranker es la pieza más cara y la que más se puede perder sin apagar el producto (<a href="' + M50 + '#degradar">M50</a>).',
         '<b>Deshaz</b> arrancando sin la variable.',
         before='en PowerShell, la variable se pone con <code>$env:FEED_RANKER_DEMORA_MS=150</code> en una línea aparte.'))

add('<h4 id="falla-viral">Una película viral</h4>\n')
add(figure(flow('fml09k3', 'Todos leen la misma clave', 'Doscientos votos a la misma película suben su puntaje en popular; mil requests leen popular y el caché local de un segundo evita casi todas las lecturas.',
                [('200 votos', 'película 318'), ('popular', 'una clave'), ('Caché 1 s', 'en el proceso'), ('Redis', '~1 lectura/s')]), '<b>Figura ML09.28.</b> La clave caliente se absorbe antes de salir del proceso.'))
add(fail(3, 'la clave caliente', 'Con el consumidor corriendo: <code>uv run python fallas.py viral</code>.',
         'En los contadores, <code>cache_popular</code> queda cerca del número de requests: casi ninguna fue a Redis por la lista. Con <code>FEED_CACHE_LOCAL_S=0</code> al arrancar, queda en 0 y puedes comparar los dos p99.',
         'Un caché de un segundo cambia lecturas proporcionales al tráfico por una por segundo y por proceso. El precio es una lista con hasta un segundo de atraso (<a href="../modules/m04-cache.html">M04</a>).',
         '<b>Deshaz</b> los votos con <code>uv run feed cargar</code>, que vacía y rellena Redis.'))

add('<h4 id="falla-canary">Un modelo malo en canary</h4>\n')
add(figure(flow('fml09k4', 'Dos puertas antes del cien por ciento', 'Primero la evaluación offline contra la línea base; después el 10 por ciento del tráfico mirando degradaciones y latencia del ranker.',
                [('--romper', 'v2 sin señal'), ('evaluar', 'puerta offline'), ('canary 10 %', 'puerta en línea'), ('volver', 'FEED_CANARY=0')]), '<b>Figura ML09.29.</b> La puerta offline lo atrapa; el canary limita el daño si alguien la salta.'))
add(fail(4, 'un modelo que no aprendió nada', '<code>uv run feed entrenar --romper</code>, <code>uv run feed evaluar</code>, y después arranca con <code>FEED_CANARY=10</code> y corre <code>uv run python fallas.py canary</code>.',
         'En <code>evaluar</code>, v2 debería quedar por debajo de v1: anota los dos NDCG@10 y sus intervalos. En <code>canary</code>, cerca del 10&#8239;% de las 610 respuestas dice <code>v2</code>, sin degradaciones nuevas: <b>un modelo malo no falla, ordena mal</b>.',
         'Las métricas de servicio no ven la calidad. Por eso la puerta que decide es la offline, y en producción se suman señales de comportamiento del grupo en canary (<a href="' + M50 + '#registro">M50</a>).',
         '<b>Deshaz</b> con <code>uv run feed entrenar</code> y arrancando sin <code>FEED_CANARY</code>.'))

# ---------------------------------------------------------------- limitaciones
add('<h2 id="limitaciones">Limitaciones</h2>\n')
add('''<h3 id="limitaciones-no-hace">Lo que no hace</h3>
<ul>
  <li>No hay autenticación ni límite de requests: cualquiera que llegue al puerto pide el feed de cualquiera y publica votos a su nombre. Por eso escucha solo en <code>127.0.0.1</code>.</li>
  <li>No registra impresiones ni mide clics: no hay calidad en línea ni experimento de verdad.</li>
  <li>No reentrena solo, no tiene registro de modelos y no vigila la deriva.</li>
  <li>Las películas nuevas no tienen vecinos ni vector hasta la próxima corrida de <code>preparar</code>.</li>
</ul>
<h3 id="limitaciones-rompe">Dónde se rompe</h3>
<ul>
  <li><code>popular</code> desempata distinto en Redis que en el repaso del entrenamiento: Redis ordena los empates por el texto del miembro, al revés.</li>
  <li>Con Redis caído, la página puede repetir películas ya vistas.</li>
  <li>MMR es síncrono: su límite de 15&#8239;ms no lo puede interrumpir.</li>
  <li><code>POST /v1/eventos</code> hace <code>flush</code> de todos los mensajes pendientes del proceso: con mucha concurrencia, una request espera a las demás.</li>
  <li>Las marcas de eventos duran 7 días y <code>cargar</code> las borra: un duplicado más viejo cuenta otra vez.</li>
  <li>El consumidor se detiene si Redis falla; hay que volver a lanzarlo.</li>
</ul>
<h3 id="limitaciones-costo">Costo y latencia, con la cuenta</h3>
''')
add(table(['Supuesto', 'Cuenta', 'Resultado'], [
    ['1 000 000 de personas activas al día, 10 páginas cada una', '10 000 000 / 86 400', '116 requests por segundo en promedio'],
    ['Pico de 3 veces el promedio', '116 × 3', '348 requests por segundo'],
    ['Cada puntuación ocupa un hilo 20&#8239;ms (mídelo)', '348 × 0.020', '7 hilos ocupados'],
    ['4 hilos por proceso, al 60&#8239;% de uso', '7 / (4 × 0.6)', '2.9, o sea 3 procesos'],
    ['Lecturas de la lista popular sin caché local', '348 × 1', '348 por segundo sobre una clave'],
    ['Con caché de 1&#8239;s', '3 procesos × 1', '3 por segundo'],
], right=()))
add('''<p>Los 20&#8239;ms son un supuesto para hacer la cuenta, no una medición: reemplázalos por tu p99 de <code>ranker</code>. El costo en dinero depende del proveedor; la forma de sacarlo está en <a href="''' + M50 + '''#costo">M50</a>.</p>
<h3 id="limitaciones-produccion">Qué cambia en producción</h3>
<ul>
  <li>Redis y Redpanda replicados, y el consumidor con varias instancias, una por partición.</li>
  <li>Registro de features al servir, para entrenar con lo que el modelo vio y no con un repaso.</li>
  <li>Índice aproximado cuando la búsqueda exacta deje de entrar (<a href="''' + ML4 + '''">ML04</a>).</li>
  <li>Registro de modelos, despliegue gradual automático y rollback por métricas de comportamiento.</li>
</ul>
''')

# ---------------------------------------------------------------- repositorio y conexiones
add(repo_box('ml09', 'Marca lo que ya viste funcionar en tu máquina.', [
    ('pruebas', '<code>uv run pytest -q</code> da 24 en verde.'),
    ('eval', 'Anoté el NDCG@10 de v1 contra lo popular, con su intervalo.'),
    ('carga', 'Corrí k6 y anoté el p99 y las degradadas.'),
    ('redis', 'Con Redis en pausa, el feed siguió respondiendo 200.'),
    ('ranker', 'Con el ranker lento, respondió con el orden popular.'),
    ('canary', 'Vi en la evaluación offline qué le pasa al modelo roto.'),
]))
add(connect([
    ('ML00, el laboratorio', f'De ahí vienen MovieLens, la partición por tiempo y la forma de medir: <a href="{ML0}">ML00</a>.'),
    ('ML01, la línea base', f'Lo popular es aquí dos cosas: la vara y el plan B (<a href="{ML1}">ML01</a>).'),
    ('ML02, comprados juntos', f'La fuente ítem a ítem es la de <a href="{ML2}">ML02</a>.'),
    ('ML04, dos torres', f'Cambia la SVD de <code>offline.vectores</code> por los vectores de <a href="{ML4}">ML04</a>: la interfaz es la misma, ids y filas normalizadas.'),
    ('La teoría', f'El serving completo está en <a href="{M50}">M50</a> y un feed a escala en <a href="{M52}">M52</a>.'),
]))
