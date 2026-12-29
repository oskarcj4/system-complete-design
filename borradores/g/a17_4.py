# Cómo comprobar (pruebas y fallas), la versión con hilos, el repositorio y cómo conectar.
import lib


def explain(g):
    f = 'fa1713'
    b = []
    for x, title, layer, steps in (
            (20, 'ORDER BY pos <-> punto', 'db', ['Limit', 'Index Scan using places_pos_gist']),
            (400, 'ORDER BY ST_Distance(pos, punto)', None, ['Limit', 'Sort', 'Seq Scan on places'])):
        b.append(lib.text(x, 22, title, 'dg-group'))
        for i, s in enumerate(steps):
            y = 36 + i * 56
            cls = None if layer else 'dg-warnbox'
            b.append(lib.box(x, y, 350, 40, s, None, layer or 'db', cls=cls))
            if i:
                b.append(lib.edge(f, f'M{x + 175} {y - 2} V{y - 14}'))
    b.append(lib.text(385, 222, 'Las filas suben de abajo hacia arriba. Con el índice, el Limit corta a las pocas filas.', 'dg-small', 'middle'))
    return g.fig(13, f, 770, 236, 'La forma de los dos planes',
                 'Con el operador de distancia, el plan es un Limit sobre un Index Scan del índice GiST. Con '
                 'ST_Distance en el ORDER BY, es un Limit sobre un Sort de un Seq Scan de toda la tabla.',
                 '\n'.join(b), 'La forma que tienes que encontrar en tu salida. Los tiempos y los buffers son los '
                 'tuyos.')


def swapped(g):
    f = 'fa1714'
    b = [
        lib.box(20, 50, 180, 56, 'PUT', 'lat -74.06, lon 4.65', 'client'),
        lib.box(260, 20, 220, 56, 'con zona de servicio', '422, no entra', 'service'),
        lib.box(260, 100, 220, 56, 'sin zona de servicio', '202, se guarda', 'db', cls='dg-warnbox'),
        lib.box(540, 100, 210, 56, 'GET nearby en Bogotá', 'no aparece', 'db', cls='dg-warnbox'),
        lib.edge(f, 'M202 66 H230 V48 H256'),
        lib.edge(f, 'M202 92 H230 V128 H256', True),
        lib.edge(f, 'M482 128 H536'),
    ]
    return g.fig(14, f, 770, 172, 'Coordenadas invertidas',
                 'Con la zona de servicio activa, la posición invertida recibe 422. Sin ella se acepta con 202 y el '
                 'repartidor desaparece de las búsquedas en Bogotá.', '\n'.join(b),
                 'El peor resultado no es un error: es un 202 y un repartidor que nadie vuelve a ver.')


def phantom(g):
    f = 'fa1715'
    b = []
    for x, title, ok, txt in ((20, 'GHOST_FILTER=false', False, ['reporta una vez', '30 s después', 'sigue en nearby']),
                              (400, 'GHOST_FILTER=true', True, ['reporta una vez', '15 s después', 'ya no está'])):
        b.append(lib.text(x, 22, title, 'dg-group'))
        for i, t in enumerate(txt):
            y = 36 + i * 54
            cls = 'dg-warnbox' if (i == 2 and not ok) else None
            b.append(lib.box(x, y, 350, 40, t, None, 'service', cls=cls))
            if i:
                b.append(lib.edge(f, f'M{x + 175} {y - 14} V{y - 2}'))
    return g.fig(15, f, 770, 204, 'El repartidor fantasma, sin filtro y con filtro',
                 'Sin filtro, un repartidor que reportó una sola vez sigue apareciendo 30 segundos después. Con '
                 'filtro, deja de aparecer a los 15.', '\n'.join(b), 'El mismo dato en Redis; cambia quién lo mira.')


def lost(g):
    f = 'fa1716'
    b = []
    for y, title, end, result, bad in ((30, 'docker compose kill: SIGKILL', 'muere', '0 filas en el historial', True),
                                       (110, 'docker compose stop: SIGTERM', 'vacía la cola', '5 filas en el historial', False)):
        b += [
            lib.text(20, y - 8, title, 'dg-group'),
            lib.box(20, y, 180, 44, '5 PUT, 202', None, 'client'),
            lib.box(250, y, 180, 44, 'cola en memoria', None, 'queue'),
            lib.box(480, y, 100, 44, end, None, 'service'),
            lib.box(560 + 50, y, 140, 44, result.split(' en ')[0], None, 'db', cls='dg-warnbox' if bad else None),
            lib.edge(f, f'M202 {y + 22} H246'),
            lib.edge(f, f'M432 {y + 22} H476'),
            lib.edge(f, f'M582 {y + 22} H606'),
        ]
    return g.fig(16, f, 770, 168, 'El lote que se pierde y el que no',
                 'Cinco posiciones esperan en la cola. Si el proceso muere con SIGKILL, el historial queda con cero '
                 'filas. Si recibe SIGTERM, vacía la cola antes de salir y quedan las cinco.', '\n'.join(b),
                 'Las cinco requests recibieron 202 en los dos casos. El 202 promete que se aceptó, no que ya está en '
                 'disco.')


def poison(g):
    f = 'fa1717'
    b = [
        lib.box(20, 40, 220, 56, 'lote: 1, 999, 2', 'una transacción', 'queue'),
        lib.box(300, 40, 190, 56, 'falla la FK', 'ninguna entra', 'db', cls='dg-warnbox'),
        lib.box(550, 14, 200, 44, 'de a una: 1 y 2 entran', None, 'db'),
        lib.box(550, 80, 200, 44, '999 se descarta', None, 'db', cls='dg-warnbox'),
        lib.edge(f, 'M242 68 H296'),
        lib.edge(f, 'M492 58 H520 V36 H546'),
        lib.edge(f, 'M492 78 H520 V102 H546'),
    ]
    return g.fig(17, f, 770, 140, 'Una fila mala dentro de un lote',
                 'La posición de un repartidor que no existe hace fallar la transacción entera. El escritor la repite '
                 'de a una: entran las buenas y se descarta solo la mala.', '\n'.join(b),
                 'Sin el segundo intento, una sola fila imposible frenaría el historial de todos para siempre.')


def parts(g):
    f = 'fa1718'
    b = [lib.box(20, 90, 130, 56, 'offer()', 'id mod 4', 'client')]
    for i in range(4):
        y = 16 + i * 54
        b += [
            lib.box(230, y, 200, 40, f'cola {i}: ids ≡ {i}', None, 'queue'),
            lib.box(490, y, 140, 40, f'hilo virtual {i}', None, 'service'),
            lib.edge(f, f'M152 118 H190 V{y + 20} H226'),
            lib.edge(f, f'M432 {y + 20} H486'),
            lib.edge(f, f'M632 {y + 20} H668 V118 H696'),
        ]
    b.append(lib.box(700, 90, 60, 56, 'PG', None, 'db'))
    return g.fig(18, f, 770, 236, 'Un escritor por partición',
                 'offer reparte cada posición según el id del repartidor módulo cuatro. Cada partición tiene su cola '
                 'y su hilo virtual, y las cuatro escriben en PostgreSQL a la vez.', '\n'.join(b),
                 'Un repartidor siempre cae en la misma cola: su orden se conserva y dos hilos nunca se disputan su '
                 'fila.')


def deadlock(g):
    f = 'fa1719'
    b = [
        lib.text(20, 22, 'Orden contrario: ciclo', 'dg-group'),
        lib.box(20, 40, 110, 44, 'T1', None, 'service'),
        lib.box(20, 140, 110, 44, 'T2', None, 'service'),
        lib.box(230, 40, 110, 44, 'fila 1', None, 'db'),
        lib.box(230, 140, 110, 44, 'fila 2', None, 'db'),
        lib.edge(f, 'M132 62 H226', False, 'tiene', 180, 54),
        lib.edge(f, 'M132 162 H226', False, 'tiene', 180, 178),
        lib.edge(f, 'M76 86 L232 136', True),
        lib.edge(f, 'M76 138 L232 88', True),
        lib.text(400, 22, 'Mismo orden: fila de espera', 'dg-group'),
        lib.box(400, 90, 100, 44, 'T2', None, 'service'),
        lib.box(540, 90, 80, 44, 'T1', None, 'service'),
        lib.box(660, 90, 90, 44, 'fila 1', None, 'db'),
        lib.edge(f, 'M502 112 H536', True),
        lib.edge(f, 'M622 112 H656'),
        lib.text(575, 162, 'T1 termina y T2 sigue', 'dg-tiny', 'middle'),
        lib.text(180, 208, 'punteado: espera', 'dg-tiny', 'middle'),
    ]
    return g.fig(19, f, 770, 220, 'Deadlock por el orden de las filas',
                 'A la izquierda, cada transacción tiene una fila y espera la de la otra. A la derecha, las dos piden '
                 'primero la fila 1: una espera y ninguna se traba.', '\n'.join(b),
                 'Un <dfn data-term="deadlock">deadlock</dfn> necesita un ciclo. Ordenar las filas lo impide.')


def provoke(cmds):
    return lib.code('bash', cmds)


def body(g):
    h = []
    add = h.append
    add('<h2 id="comprueba">Cómo comprobar que funciona</h2>\n')
    add('<h3 id="comprueba-pruebas">Las pruebas</h3>\n')
    add('<p>Veintiuna pruebas contra un PostGIS y un Redis de verdad, que Testcontainers levanta solo. No usan '
        'PgBouncer. El reloj es de mentira: avanzar 16 segundos es una línea, sin esperar. Cuatro de las pruebas, las '
        'de concurrencia, están en <a href="#hilos">La versión con hilos</a>.</p>\n')
    add(g.test('TestcontainersConfig'))
    add(g.test('MutableClock'))
    add(g.test('IntegrationTest'))
    add(g.solution('Ver PlacesTest (6 pruebas)', g.test('places/PlacesTest')))
    add(g.solution('Ver LiveDriversTest (5 pruebas) y RedisDownTest (1)', g.test('drivers/LiveDriversTest') + g.test('drivers/RedisDownTest')))
    add(g.solution('Ver HistoryTest (5 pruebas)', g.test('history/HistoryTest')))
    add(lib.code('bash', 'mvn verify'))
    add('<p>Con <code>ConcurrencyTest</code> ya creado, el resumen tiene que decir <code>Tests run: 21, Failures: 0, '
        'Errors: 0</code>. La primera corrida descarga las dos imágenes.</p>\n')

    add('<h3 id="comprueba-indice">El índice se usa, y sin el operador no</h3>\n')
    add('<p>Con los 20&#8239;000 lugares sembrados, pide el plan de las dos formas de escribir la pregunta:</p>\n')
    add(provoke('./scripts/psql.sh -c "EXPLAIN (ANALYZE, BUFFERS)\n'
                'SELECT id FROM places\n'
                'ORDER BY pos <-> ST_SetSRID(ST_MakePoint(-74.06, 4.65), 4326)::geography LIMIT 5"\n\n'
                './scripts/psql.sh -c "EXPLAIN (ANALYZE, BUFFERS)\n'
                'SELECT id FROM places\n'
                'ORDER BY ST_Distance(pos, ST_SetSRID(ST_MakePoint(-74.06, 4.65), 4326)::geography) LIMIT 5"'))
    add(explain(g))
    add('<p>Anota el <code>Execution Time</code> y los <code>Buffers</code> de cada uno. Después repite la primera '
        'con <code>LIMIT 500</code> y mira cuánto cambian: el costo del índice crece con lo que pides, no con el '
        'tamaño de la tabla.</p>\n')

    add('<h3 id="comprueba-invertidas">Falla: las coordenadas al revés</h3>\n')
    add(swapped(g))
    add(lib.fail(1, 'un repartidor en la Antártida',
                 'Apaga la zona de servicio, manda la posición invertida del repartidor 50 y búscalo donde debería estar:' + provoke(
                     'SERVICE_AREA_CHECK=false docker compose up -d app\n'
                     'docker compose ps app        # espera a healthy\n'
                     'curl -s -i -X PUT http://localhost:8080/api/drivers/50/position \\\n'
                     '  -H "Content-Type: application/json" -d \'{"lat": -74.06, "lon": 4.65}\'\n'
                     'curl -s "http://localhost:8080/api/drivers/nearby?lat=4.65&lon=-74.06&radius=5000"\n'
                     './scripts/psql.sh -c "SELECT ST_Distance(pos, ST_SetSRID(ST_MakePoint(-74.06, 4.65), 4326)::geography)/1000 AS km\n'
                     '                      FROM driver_last WHERE driver_id = 50"'),
                 'El PUT responde 202 con <code>live: true</code>, el 50 no aparece en la búsqueda y la distancia sale en miles de kilómetros: solo en latitud hay 4.65 − (−74.06) = 78.71 grados, unos 8&#8239;700&#8239;km a 111&#8239;km por grado.',
                 'Nada falla: no hay excepción ni alerta. En un sistema real se descubre cuando los pedidos de una zona dejan de asignarse.',
                 'Ahora intenta lo mismo con un lugar: <code>./scripts/psql.sh -c "INSERT INTO places (name, category, pos) VALUES (\'x\', \'tienda\', ST_SetSRID(ST_MakePoint(4.65, -74.06), 4326)::geography)"</code> tiene que fallar por la restricción <code>places_in_area</code>. Deshaz con <code>docker compose up -d app</code> y repite el PUT: ahora es 422.'))

    add('<h3 id="comprueba-fantasma">Falla: el repartidor fantasma</h3>\n')
    add(phantom(g))
    add(lib.fail(2, 'alguien que ya no está',
                 'Apaga el filtro, reporta una sola vez y espera más que el TTL:' + provoke(
                     'GHOST_FILTER=false docker compose up -d app\n'
                     'docker compose ps app        # espera a healthy\n'
                     'curl -s -X PUT http://localhost:8080/api/drivers/60/position \\\n'
                     '  -H "Content-Type: application/json" -d \'{"lat": 4.6500, "lon": -74.0600}\'\n'
                     'sleep 30\n'
                     'curl -s "http://localhost:8080/api/drivers/nearby?lat=4.65&lon=-74.06&radius=500"\n'
                     'docker compose exec redis redis-cli ZSCORE drivers:seen 60'),
                 'El 60 sigue en la lista, a unos pocos metros, y <code>ZSCORE</code> devuelve la hora de hace 30 segundos en milisegundos.',
                 'Le asignarías un pedido a alguien que no lo va a ver.',
                 'Deshaz con <code>docker compose up -d app</code>: el 60 desaparece de la respuesta de inmediato y, a los pocos segundos, el log dice <code>barridos 1 repartidores sin señal</code> (o más, si quedaban otros).'))

    add('<h3 id="comprueba-redis">Falla: Redis se cae</h3>\n')
    add(lib.fail(3, 'sin Redis, pero contestando',
                 'Con repartidores moviéndose (<code>sh scripts/mover.sh 20 60</code> en otra terminal), detén Redis:' + provoke(
                     'docker compose stop redis\n'
                     'curl -s -w "\\n%{time_total} s\\n" "http://localhost:8080/api/drivers/nearby?lat=4.65&lon=-74.06&radius=2000"\n'
                     'docker compose logs --tail 5 app'),
                 'La respuesta llega con <code>"source": "postgres"</code> y los mismos repartidores, tarda como mucho alrededor de medio segundo más que antes, y el log dice <code>cercanos desde PostgreSQL</code>. Las posiciones nuevas siguen entrando, con <code>live: false</code>.',
                 'La función que más importa sigue viva cuando se cae la pieza que la hacía rápida. Pero toda la carga que iba a Redis ahora va a la base: en un sistema real hay que saber si la aguanta.',
                 'Deshaz con <code>docker compose start redis</code>. Redis vuelve vacío y se llena solo con la siguiente ronda de reportes.'))

    add('<h3 id="comprueba-lote">Falla: el lote perdido</h3>\n')
    add(lost(g))
    add(lib.fail(4, 'un 202 que no llegó a disco',
                 'Agranda la ventana del lote a un minuto, manda cinco posiciones y mata el proceso:' + provoke(
                     'FLUSH_EVERY=60s docker compose up -d app\n'
                     'docker compose ps app        # espera a healthy\n'
                     'for i in 101 102 103 104 105; do\n'
                     '  curl -s -X PUT http://localhost:8080/api/drivers/$i/position \\\n'
                     '    -H "Content-Type: application/json" -d \'{"lat": 4.65, "lon": -74.06}\'; echo\n'
                     'done\n'
                     'curl -s http://localhost:8080/api/history/stats\n'
                     'docker compose kill app\n'
                     './scripts/psql.sh -c "SELECT count(*) FROM driver_history WHERE driver_id BETWEEN 101 AND 105"'),
                 'Las cinco responden 202, los contadores muestran <code>pending: 5</code> y, después del <code>kill</code>, la cuenta es 0. Repite todo cambiando <code>kill</code> por <code>stop</code>: ahora son 5, porque el apagado vacía la cola.',
                 'Es el precio del write-behind, y hay que decidirlo a sabiendas: para un recorrido, perder un segundo es aceptable; para un cobro, no.',
                 'Deshaz con <code>docker compose up -d app</code>, sin la variable.'))

    add('<h3 id="comprueba-base">Falla: la base se cae y vuelve</h3>\n')
    add(lib.fail(5, 'el buffer aguanta',
                 'Detén PostgreSQL mientras se mueven repartidores y mira los contadores dos veces:' + provoke(
                     'docker compose stop postgres\n'
                     'curl -s http://localhost:8080/api/history/stats ; sleep 10\n'
                     'curl -s http://localhost:8080/api/history/stats\n'
                     'docker compose start postgres ; sleep 10\n'
                     'curl -s http://localhost:8080/api/history/stats'),
                 'Con la base detenida, <code>pending</code> y <code>failedBatches</code> suben y los PUT siguen respondiendo 202. Al volver, <code>written</code> alcanza a <code>accepted</code> y <code>pending</code> baja a cerca de cero. Los cercanos siguen saliendo de Redis.',
                 'La escritura a disco se atrasa sin que el repartidor lo note. Con 10&#8239;000 lugares y 100 posiciones por segundo, la caída puede durar unos 100 segundos antes de empezar a rechazar.',
                 'No hay nada que deshacer.'))

    add('<h3 id="comprueba-fila">Falla: una fila que la base rechaza</h3>\n')
    add(poison(g))
    add(lib.fail(6, 'el repartidor 999',
                 'La API no comprueba que el repartidor exista; la base sí. Manda uno que no existe:' + provoke(
                     'curl -s -X PUT http://localhost:8080/api/drivers/999/position \\\n'
                     '  -H "Content-Type: application/json" -d \'{"lat": 4.65, "lon": -74.06}\'\n'
                     'sleep 3\n'
                     'curl -s http://localhost:8080/api/history/stats\n'
                     'docker compose logs --tail 5 app'),
                 '<code>discarded</code> sube en 1, el log dice <code>posición descartada, repartidor 999</code> y el resto se sigue escribiendo. Además, el 999 aparece en <code>nearby</code>: Redis no sabe de claves foráneas.',
                 'Un lote es todo o nada. Sin separar la fila mala, el escritor reintentaría el mismo lote para siempre. En producción, el id sale del token del repartidor y este caso no llega.',
                 'Sácalo del mapa con <code>curl -X DELETE http://localhost:8080/api/drivers/999/position</code>.'))

    add('<h2 id="hilos">La versión con hilos</h2>\n')
    add('<p>El <code>PUT</code> ya corre en muchos hilos a la vez: <code>ArrayBlockingQueue</code> es segura para eso '
        'y los contadores son <code>Atomic</code>. Donde hay un solo hilo es en la escritura. Con un lote por segundo '
        'sobra; deja de sobrar cuando un lote tarda en escribirse más de lo que tarda en llenarse el siguiente, y '
        'entonces <code>pending</code> crece sin parar. La teoría de las race conditions y los pools es de la guía AH, '
        '"Hilos en Java".</p>\n')
    add(parts(g))
    add(g.java('history/ParallelBatchWriter'))
    add('<p>No cambia nada más: <code>HistoryConfig</code>, que ya tienes, elige este bean con '
        '<code>app.history.writer=parallel</code>. Cada partición es un <code>BatchWriter</code> entero, con su cola, '
        'sus reintentos y su apagado. Los hilos son virtuales: casi todo el tiempo están esperando a la red.</p>\n')
    add(lib.code('bash', 'HISTORY_WRITER=parallel HISTORY_THREADS=4 docker compose up -d app'))
    add(g.why('Repartir por repartidor: cada id tiene un único hilo que lo escribe.',
              'Varios hilos sacando de una sola cola. Reparte mejor la carga, pero dos lotes con el mismo repartidor pueden confirmarse en cualquier orden, y quedan el <code>WHERE</code> del upsert y el orden de las filas como únicas defensas.',
              'Cuatro colas de 2&#8239;500 en lugar de una de 10&#8239;000: una partición cargada rechaza aunque las otras estén vacías. Y más hilos que conexiones del pool de Hikari (10) solo agregan espera.'))
    add('<h3 id="hilos-fallas">Las fallas de concurrencia, con JUnit</h3>\n')
    add('<p>Cuatro pruebas. Ocho hilos ofrecen 200 posiciones cada uno, soltados a la vez con un '
        '<code>CountDownLatch</code>, y ninguna se pierde. Con 1&#8239;000 posiciones de 10 repartidores, la última '
        'guardada es la más nueva. Dos transacciones que bloquean dos filas en orden contrario, detenidas en un '
        '<code>CyclicBarrier</code> con una fila cada una, terminan con una abortada. Y las mismas filas en el orden '
        'que produce <code>latestPerDriver</code>, 50 veces seguidas, no fallan nunca. El <code>@Timeout</code> '
        'convierte un cuelgue en una prueba roja.</p>\n')
    add(deadlock(g))
    add(g.test('history/ConcurrencyTest'))
    add(lib.code('bash', 'mvn test -Dtest=ConcurrencyTest'))
    add('<p>Tienen que pasar las cuatro. Para ver que las pruebas detectan algo, cambia el '
        '<code>new TreeMap&lt;&gt;()</code> de <code>latestPerDriver</code> por un <code>new LinkedHashMap&lt;&gt;()</code> '
        '(con su import) y vuelve a correrlas: <code>sortedBatchesNeverDeadlock</code> debería empezar a fallar con un '
        'error de bloqueo, porque las dos tareas ya no piden las filas en el mismo orden. Si en una corrida pasa '
        'igual, córrela otra vez: depende de que las dos transacciones se crucen. Vuelve a dejar el '
        '<code>TreeMap</code>.</p>\n')
    add('<p>¿Cuándo importa el orden si cada repartidor tiene un solo hilo? Cuando corren dos instancias de la '
        'aplicación: cada una tiene su escritor, las dos pueden tocar las mismas filas, y el orden por id es lo que '
        'evita que se traben.</p>\n')
    add(lib.table(['', 'Un escritor', 'Uno por partición'], [
        ['Hilos que escriben', '1', '4 (<code>HISTORY_THREADS</code>)'],
        ['Orden por repartidor', 'Por la cola única', 'Por la partición'],
        ['Transacciones a la vez', '1', 'Hasta 4'],
        ['Capacidad del buffer', '10&#8239;000 compartidos', '2&#8239;500 por partición'],
        ['Filas por lote', 'Todas las que junte', 'Unas cuatro veces menos'],
        ['Cuándo conviene', 'Por defecto', 'Cuando <code>pending</code> crece con la base sana'],
    ]))

    add(lib.repo_box('a17', 'Sube el proyecto a un repositorio propio, por ejemplo <code>a17-cerca</code>, y pega aquí el enlace.', [
        ('verify', 'Las veintiuna pruebas pasan con <code>mvn verify</code>.'),
        ('indice', 'Comparaste los dos planes: con <code>&lt;-&gt;</code> aparece <code>places_pos_gist</code> y con <code>ST_Distance</code>, un <code>Seq Scan</code>.'),
        ('invertidas', 'Mandaste las coordenadas al revés y encontraste al repartidor a miles de kilómetros.'),
        ('fantasma', 'Viste al repartidor fantasma sin el filtro, y cómo desaparece con él.'),
        ('redis', 'Con Redis detenido, los cercanos salieron de PostgreSQL.'),
        ('lote', 'Perdiste un lote con <code>kill</code> y lo conservaste con <code>stop</code>.'),
        ('base', 'Detuviste PostgreSQL y el buffer se vació al volver.'),
        ('hilos', 'Corriste <code>ConcurrencyTest</code> y la viste fallar al quitar el orden.'),
    ]))

    add(lib.connect([
        ('Con A00, el laboratorio', 'Es la misma división: la aplicación entra por PgBouncer en modo transaction y Flyway va directo. Lo nuevo es la imagen de PostgreSQL, que trae PostGIS; las demás piezas de <a href="a00-laboratorio.html">A00</a> no cambian.'),
        ('Con A01, detrás de Nginx', 'Dos réplicas detrás de <a href="a01-nginx.html">Nginx</a> comparten Redis, así que responden lo mismo. Cada una tiene su buffer: ahí es donde el orden por id de <code>PositionStore</code> empieza a importar.'),
        ('Con A03, caché que aguanta un pico', 'Los lugares cercanos a una esquina concurrida se piden miles de veces. Se pueden cachear redondeando las coordenadas a una celda, como en <a href="a03-cache.html">A03</a>, a cambio de que la respuesta sea la de la celda y no la del punto exacto.'),
        ('Con A07, Kubernetes', 'El vaciado del buffer depende de que el pod reciba SIGTERM y tenga tiempo: el período de gracia de <a href="a07-kubernetes.html">A07</a> tiene que ser mayor que lo que tarda el último lote.'),
        ('Con A09, colas', 'Si perder un lote no es aceptable, pon un stream de Redis entre el PUT y el escritor, como el de <a href="a09-colas.html">A09</a>: la posición queda pendiente hasta el <code>XACK</code>, y la clave primaria del historial ya absorbe las repeticiones.'),
        ('Con A10, cuando Redis se cae', 'Un <a href="a10-circuit-breaker.html">circuit breaker</a> delante de Redis evita que cada request pague el timeout antes de ir a PostgreSQL.'),
        ('Con A14, observabilidad', '<code>pending</code>, <code>rejected</code> y <code>discarded</code> son las tres métricas que merecen una alerta. Con <a href="a14-observabilidad.html">A14</a> dejan de ser un endpoint que alguien tiene que mirar.'),
    ]))
    return ''.join(h)
