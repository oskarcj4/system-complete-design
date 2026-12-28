# Paso a paso, pasos 5 a 9 (Redis, fantasmas, lotes, API y arranque) y las decisiones guiadas.
import lib


def zsets(g):
    f = 'fa178'

    def rows(x, title, head, data):
        out = [lib.text(x, 22, title, 'dg-group'),
               f'<rect class="dg-layer" style="--c: var(--l-cache)" x="{x}" y="34" width="330" height="{40 + 22 * len(data)}" rx="8"/>',
               lib.text(x + 14, 56, head[0], 'dg-tiny'), lib.text(x + 316, 56, head[1], 'dg-tiny', 'end')]
        for i, (m, s) in enumerate(data):
            out.append(lib.text(x + 14, 80 + 22 * i, m, 'dg-small dg-mono'))
            out.append(lib.text(x + 316, 80 + 22 * i, s, 'dg-small dg-mono', 'end'))
        return ''.join(out)

    b = [
        rows(20, 'drivers:geo', ('miembro', 'score: geohash de 52 bits'), [('31', 'por posición'), ('7', 'por posición'), ('12', 'por posición')]),
        rows(420, 'drivers:seen', ('miembro', 'score: hora en ms'), [('12', 'hace 40 s'), ('31', 'hace 3 s'), ('7', 'hace 1 s')]),
        lib.text(385, 190, 'Los mismos miembros en los dos. El orden de cada uno sirve para una pregunta distinta:', 'dg-small', 'middle'),
        lib.text(385, 210, '¿quién está en esta zona? y ¿quién lleva demasiado callado?', 'dg-small', 'middle'),
    ]
    return g.fig(8, f, 770, 224, 'Los dos conjuntos ordenados de Redis',
                 'drivers:geo guarda cada repartidor con un score calculado desde su posición. drivers:seen guarda los '
                 'mismos repartidores con la hora de su último reporte. El repartidor 12 lleva 40 segundos sin reportar.',
                 '\n'.join(b), 'Un índice geográfico de Redis es un conjunto ordenado: se borra con <code>ZREM</code> '
                 'y sus miembros no vencen uno por uno.')


def ghost(g):
    f = 'fa179'
    b = [
        '<path class="sim-axis" d="M40 100 H740"/>',
    ]
    for x, t in ((60, 't = 0 s'), (200, '2 s'), (340, '4 s'), (640, '19 s')):
        b.append(f'<path class="sim-axis" d="M{x} 94 V106"/>')
        b.append(lib.text(x, 124, t, 'dg-tiny', 'middle'))
    for x in (60, 200, 340):
        b.append(f'<circle class="dg-arrow" cx="{x}" cy="100" r="6"/>')
        b.append(lib.text(x, 80, 'reporta', 'dg-tiny', 'middle'))
    b += [
        '<rect class="dg-warnbox" x="380" y="30" width="250" height="44" rx="6"/>',
        lib.text(505, 57, 'sin señal: fantasma durante 15 s', 'dg-small', 'middle'),
        '<rect class="dg-layer" style="--c: var(--l-service)" x="640" y="30" width="110" height="44" rx="6"/>',
        lib.text(695, 57, 'filtrado', 'dg-small', 'middle'),
        lib.text(40, 152, 'El filtro de nearby.lua lo esconde en cuanto pasa el TTL. El barrido, cada 5 s, lo borra de los dos conjuntos.', 'dg-small'),
    ]
    return g.fig(9, f, 770, 168, 'La vida de un repartidor que deja de reportar',
                 'Reporta en 0, 2 y 4 segundos y después nada. Hasta los 19 segundos sigue apareciendo; desde ahí, '
                 'quince segundos después del último reporte, se filtra.', '\n'.join(b),
                 'El TTL es una decisión de producto: cuánto tiempo prefieres mostrar a alguien que quizá ya no está.')


def batch(g):
    f = 'fa1710'
    b = [
        lib.box(20, 40, 110, 52, 'PUT', 'offer()', 'client'),
        lib.text(285, 26, 'ArrayBlockingQueue, capacidad 10 000', 'dg-group', 'middle'),
        '<rect class="dg-frame" x="170" y="40" width="230" height="52" rx="6"/>',
    ]
    for i in range(7):
        b.append(f'<rect class="dg-layer" style="--c: var(--l-queue)" x="{180 + i * 30}" y="50" width="24" height="32" rx="3"/>')
    b += [
        lib.box(440, 40, 130, 52, 'un hilo', '500 o 1 s', 'service'),
        lib.box(620, 40, 130, 52, 'PostgreSQL', 'un commit', 'db'),
        lib.edge(f, 'M132 66 H166'),
        lib.edge(f, 'M402 66 H436'),
        lib.edge(f, 'M572 66 H616'),
        '<path class="dg-feedback" d="M75 94 V126 H285 V100" marker-end="url(#fa1710a)"/>',
        lib.text(180, 144, 'cola llena: offer devuelve false', 'dg-tiny', 'middle'),
        '<path class="dg-feedback" d="M685 94 V126 H505 V100" marker-end="url(#fa1710a)"/>',
        lib.text(595, 144, 'falla: reintenta el mismo lote', 'dg-tiny', 'middle'),
        lib.text(385, 176, 'Lo que está en la cola o en el lote solo existe en la memoria del proceso.', 'dg-small', 'middle'),
    ]
    return g.fig(10, f, 770, 192, 'El escritor por lotes',
                 'Cada PUT deja la posición en una cola acotada. Un hilo junta hasta 500 posiciones o las que haya '
                 'después de un segundo y las escribe en una transacción. Si la cola está llena se rechaza, y si la '
                 'transacción falla se reintenta.', '\n'.join(b),
                 'La cola acotada es el <dfn data-term="backpressure">backpressure</dfn>: con la base caída, la '
                 'memoria no crece sin límite.')


def shutdown(g):
    f = 'fa1711'
    steps = [('SIGTERM', 'compose stop'), ('servidor web', 'termina las requests'), ('escritor', 'vacía la cola'), ('pool y JVM', 'se cierran')]
    return lib.figure(lib.flow(f, 'El orden del apagado',
                               'Al recibir SIGTERM primero termina el servidor web, después el escritor vacía su cola y '
                               'al final se cierran el pool de conexiones y la JVM.', steps),
                      '<b>Figura A17.11.</b> El orden sale de la fase de <code>SmartLifecycle</code>. Con '
                      '<code>kill -9</code> no corre ninguno de estos pasos.')


def degrade(g):
    f = 'fa1712'
    b = [
        lib.box(20, 70, 160, 56, 'GET nearby', None, 'client'),
        lib.box(280, 20, 200, 56, 'Redis contesta', 'source: redis', 'cache'),
        lib.box(280, 130, 200, 56, 'timeout de 500 ms', 'source: postgres', 'db'),
        lib.edge(f, 'M182 88 H230 V48 H276'),
        lib.edge(f, 'M182 108 H230 V158 H276', True),
        lib.text(500, 44, 'posición de hace instantes', 'dg-small'),
        lib.text(500, 62, 'orden por la esfera de Redis', 'dg-small'),
        lib.text(500, 154, 'posición del último lote,', 'dg-small'),
        lib.text(500, 172, 'hasta 1 s más vieja', 'dg-small'),
    ]
    return g.fig(12, f, 770, 204, 'La degradación sin Redis',
                 'Si Redis contesta, los cercanos salen de ahí. Si el comando tarda más de 500 milisegundos o falla, '
                 'salen de la tabla driver_last de PostgreSQL y la respuesta lo dice.', '\n'.join(b),
                 '<dfn data-term="graceful-degradation">Degradación elegante</dfn>: una respuesta algo más vieja, '
                 'marcada como tal, en lugar de un error.')


def body(g):
    h = []
    add = h.append

    add('<h3 id="paso-redis">Paso 5. Las posiciones de ahora, en Redis GEO</h3>\n')
    add('<p>Un reporte dura dos segundos: el siguiente lo pisa. Guardarlo como fila de una tabla con índice espacial '
        'es actualizar el índice 100 veces por segundo para un dato que casi nadie va a leer antes de que cambie. '
        'Redis lo tiene en memoria: <code>GEOADD</code> lo guarda y <code>GEOSEARCH</code> devuelve los que están '
        'dentro de un radio, ordenados, con costo O(N+log(M)), donde N son los puntos de la caja que envuelve el '
        'radio y M los que caen dentro del círculo <span class="badge badge--doc">Documentado</span>.</p>\n')
    add(zsets(g))
    add('<p>Tres cosas de Redis GEO que cambian el diseño <span class="badge badge--doc">Documentado</span>: el orden '
        'es longitud y después latitud; las latitudes van de −85.05112878 a 85.05112878; y la distancia supone una '
        'Tierra esférica, con errores de hasta 0.5&#8239;% en casos extremos. PostGIS mide sobre el elipsoide, así '
        'que los metros de las dos fuentes no van a coincidir en el último decimal.</p>\n')
    add(g.file('src/main/resources/redis/report.lua', 'lua'))
    add(g.file('src/main/resources/redis/nearby.lua', 'lua'))
    add(g.java('drivers/NearbyDriver'))
    add(g.java('drivers/LiveDrivers'))
    add(g.why('Scripts de Lua: cada uno corre entero sin que otro comando se meta en medio, así los dos conjuntos no se contradicen.',
              'Mandar <code>GEOADD</code> y <code>ZADD</code> por separado. Si la app muere entre los dos, queda un repartidor en un conjunto y no en el otro.',
              'Un script largo detiene a todo Redis mientras corre. <code>nearby.lua</code> recorre todos los puntos del radio: por eso la API limita el radio a 5&#8239;km. En Redis Cluster, las dos claves tendrían que compartir <em>hash tag</em> para vivir en el mismo slot.'))

    add('<h3 id="paso-fantasmas">Paso 6. El repartidor fantasma</h3>\n')
    add('<p>Un teléfono que se queda sin batería no avisa. Con un <code>SET</code> normal le pondrías un '
        '<dfn data-term="ttl">TTL</dfn> y listo, pero un índice geográfico es una sola clave: el vencimiento se le '
        'pone a la clave entera, no a cada miembro. Por eso existe el segundo conjunto, con la hora del último '
        'reporte.</p>\n')
    add(ghost(g))
    add('<p>Hay dos mecanismos y hacen cosas distintas. El <strong>filtro</strong> de <code>nearby.lua</code> hace '
        'correcta la respuesta: un fantasma no aparece aunque siga guardado. El <strong>barrido</strong> solo evita '
        'que los conjuntos crezcan para siempre. Si el barrido se atrasa o no corre, ninguna respuesta cambia.</p>\n')
    add(g.file('src/main/resources/redis/sweep.lua', 'lua'))
    add(g.java('drivers/GhostSweeper'))
    add(g.why('Filtrar al leer y barrer en segundo plano.',
              'Una clave por repartidor con TTL, más las notificaciones de expiración de Redis para sacarlo del índice. Las notificaciones son Pub/Sub: si nadie escucha en ese momento, se pierden.',
              'Un <code>COUNT 10</code> en <code>GEOSEARCH</code> antes de filtrar devolvería los 10 más cercanos, incluidos los fantasmas, y la respuesta saldría corta. Por eso el script filtra primero y cuenta después.'))

    add('<h3 id="paso-lotes">Paso 7. El recorrido, en lotes</h3>\n')
    add('<p>El historial sí tiene que sobrevivir: sirve para reclamos, para facturar kilómetros y para reconstruir '
        'qué pasó. No necesita estar en disco en el mismo milisegundo. Es un '
        '<dfn data-term="write-behind">write-behind</dfn> (<a href="../modules/m04-cache.html#patrones">patrones, en M04</a>): '
        'se acepta en memoria y se escribe después, junto con otras.</p>\n')
    add(batch(g))
    add(g.java('history/Position'))
    add(g.java('history/PositionWriter'))
    add('<p><code>PositionStore</code> es la única clase que escribe posiciones. Las dos sentencias son '
        '<a href="../modules/m05-bases-de-datos.html#tx-ciclo">una sola transacción</a>, y las dos se pueden repetir: '
        'el historial ignora una fila que ya está y <code>driver_last</code> solo avanza en el tiempo. Eso es lo que '
        'hace segura la <dfn data-term="idempotencia">repetición</dfn> de un lote del que no sabes si tuvo commit.</p>\n')
    add(g.java('history/PositionStore'))
    add(g.java('history/BatchWriter'))
    add('<p>Fíjate en qué atrapa <code>writeWithRetry</code>: <code>RuntimeException</code>, no solo '
        '<code>DataAccessException</code>. Con la base caída, lo que falla es abrir la transacción, y esa excepción de '
        'Spring es una <code>TransactionException</code>, de otra familia. Y la violación de integridad se trata '
        'aparte: reintentar una fila que la base rechaza es reintentarla para siempre, con todo el lote detrás.</p>\n')
    add(shutdown(g))
    add(g.java('history/HistoryConfig'))
    add('<p><code>HistoryConfig</code> nombra también a <code>ParallelBatchWriter</code>, la variante con hilos. '
        'Cópialo ahora para que compile; se explica en <a href="#hilos">La versión con hilos</a>.</p>\n')
    add(g.java('history/ParallelBatchWriter'))
    add(g.why('Una cola en memoria, acotada, y un solo escritor. Se pierde lo que haya en la memoria si el proceso muere de golpe: como mucho, lo de alrededor de un segundo.',
              'Escribir cada posición en la request, o una cola durable (un stream de Redis o Kafka) entre la API y la base. La primera cuesta una transacción por reporte; la segunda, otra pieza que operar.',
              'Con la base caída durante mucho rato, la cola se llena: a 100 posiciones por segundo, 10&#8239;000 lugares alcanzan para 100 segundos. Después, <code>history</code> empieza a volver en <code>false</code>.'))

    add('<h3 id="paso-api">Paso 8. La API, el respaldo y los errores</h3>\n')
    add('<p><code>DriverService</code> decide qué pasa cuando Redis no contesta. El comando espera 500&#8239;ms como '
        'mucho (<a href="../modules/m04-cache.html#caida">cuando la caché cae, en M04</a>), y la respuesta sale de '
        '<code>driver_last</code>.</p>\n')
    add(degrade(g))
    add(g.java('drivers/DriverRepository'))
    add(g.java('drivers/Nearby'))
    add(g.java('drivers/TrackPoint'))
    add(g.java('drivers/Accepted'))
    add(g.java('drivers/DriverService'))
    add(g.java('drivers/DriverController'))
    add(g.java('web/ApiErrors'))
    add(g.java('web/HealthController'))
    add(g.why('El <dfn data-term="health-check">health check</dfn> mira solo la base.',
              'Incluir Redis. Con Redis caído, todas las réplicas se marcarían enfermas a la vez y un orquestador las reiniciaría, aunque estaban contestando bien desde PostgreSQL.',
              'Con Redis caído, cada request paga hasta 500&#8239;ms antes de ir a la base. Con mucho tráfico eso ocupa hilos y conexiones: ahí va un <a href="a10-circuit-breaker.html">circuit breaker</a>, como el de A10.'))

    add('<h3 id="paso-arrancar">Paso 9. Arrancar, sembrar y mover</h3>\n')
    add('<p>Compila sin pruebas, levanta todo y siembra los lugares. Las pruebas vienen en '
        '<a href="#comprueba">la sección siguiente</a>.</p>\n')
    add(lib.code('bash', 'mvn -q package -DskipTests\ndocker compose up -d --build\ndocker compose ps\n'
                         './scripts/psql.sh < scripts/sembrar.sql\n./scripts/psql.sh -c "SELECT count(*) FROM places"'))
    add('<p>Los cuatro servicios tienen que quedar <code>healthy</code> y la cuenta tiene que dar 20&#8239;000. '
        'Si usas <code>./mvnw</code>, cambia <code>mvn</code> por <code>./mvnw</code>. Ahora, en otra terminal, pon '
        '20 repartidores a moverse durante un minuto:</p>\n')
    add(g.file('scripts/mover.sh'))
    add(lib.code('bash', 'sh scripts/mover.sh 20 30'))
    add('<p>Mientras corre, pregunta:</p>\n')
    add(lib.code('bash', 'curl -s "http://localhost:8080/api/places/nearest?lat=4.65&lon=-74.06&k=3"\n'
                         'curl -s "http://localhost:8080/api/places/within?lat=4.65&lon=-74.06&radius=300&limit=5"\n'
                         'curl -s "http://localhost:8080/api/zones/at?lat=4.65&lon=-74.06"\n'
                         'curl -s "http://localhost:8080/api/drivers/nearby?lat=4.65&lon=-74.06&radius=1000&limit=5"\n'
                         'curl -s "http://localhost:8080/api/drivers/1/track?limit=3"\n'
                         'curl -s "http://localhost:8080/api/history/stats"'))
    add('<p>Lo que tiene que aparecer: tres lugares con <code>meters</code> crecientes; la zona '
        '<code>Chapinero</code>; hasta cinco repartidores con <code>"source": "redis"</code>; tres posiciones del '
        'repartidor 1, la más nueva primero; y en los contadores, <code>written</code> que crece y '
        '<code>rejected</code> y <code>discarded</code> en cero. Espera 20 segundos después de que termine el script y '
        'repite la de <code>nearby</code>: la lista tiene que salir vacía.</p>\n')

    add('<h2 id="decisiones">Decisiones guiadas</h2>\n')
    add('<p>Ocho preguntas sobre lo que acabas de construir. Contesta antes de mirar las fallas.</p>\n')
    add('<div data-exercise="a17-cercania"></div>\n')
    return ''.join(h)
