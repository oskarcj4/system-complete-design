# Objetivos, la excusa, los endpoints, las dependencias y la infraestructura.
import lib

E = lib.E


def arch(g):
    f = 'fa171'
    b = [
        lib.box(20, 20, 130, 60, 'cliente', 'curl', 'client', 'cliente'),
        lib.box(20, 120, 130, 60, 'repartidores', 'mover.sh', 'client', 'repartidores'),
        lib.box(240, 62, 170, 76, 'app', 'Spring Boot', 'service', 'app'),
        lib.box(520, 20, 230, 60, 'Redis 8.10', 'drivers:geo, drivers:seen', 'cache', 'redis'),
        lib.box(520, 122, 90, 60, 'PgBouncer', 'pool', 'queue', 'pgbouncer'),
        lib.box(660, 122, 90, 60, 'PostGIS', 'PG 18', 'db', 'postgres'),
        lib.edge(f, 'M152 50 H196 V84 H236'),
        lib.text(196, 40, 'GET cercanos', 'dg-tiny', 'middle'),
        lib.edge(f, 'M152 150 H196 V118 H236'),
        lib.text(196, 172, 'PUT posición', 'dg-tiny', 'middle'),
        lib.edge(f, 'M412 84 H464 V50 H516'),
        lib.text(464, 40, 'Lua: GEO', 'dg-tiny', 'middle'),
        lib.edge(f, 'M412 116 H464 V152 H516'),
        lib.text(464, 172, 'SQL, lotes', 'dg-tiny', 'middle'),
        lib.edge(f, 'M612 152 H656'),
        lib.text(385, 214, 'La app guarda el lote en memoria hasta 1 s antes de escribirlo.', 'dg-small', 'middle'),
    ]
    return g.fig(1, f, 770, 230, 'Las piezas de la guía',
                 'El cliente pide lo cercano y los repartidores mandan su posición a la aplicación. La aplicación '
                 'guarda las posiciones de ahora en Redis y escribe en PostgreSQL con PostGIS a través de PgBouncer, '
                 'en lotes.', '\n'.join(b),
                 'Dos ritmos distintos sobre el mismo mapa. Los lugares y las zonas casi no cambian y se consultan en '
                 'PostGIS. Las posiciones cambian cada dos segundos: la de ahora va a Redis y el recorrido llega a '
                 'PostgreSQL en lotes.', arch=True)


def naive(g):
    f = 'fa172'
    b = [
        lib.text(20, 24, 'Sin índice espacial', 'dg-group'),
        '<rect class="dg-warnbox" x="20" y="36" width="350" height="128" rx="8"/>',
        lib.text(36, 62, 'ORDER BY ST_Distance(pos, punto) LIMIT 5', 'dg-tiny dg-mono'),
        lib.text(36, 88, 'calcula la distancia a las 20 000 filas,', 'dg-small'),
        lib.text(36, 108, 'las ordena y tira 19 995.', 'dg-small'),
        lib.text(36, 142, 'El costo crece con la tabla.', 'dg-small'),
        lib.text(400, 24, 'Con GiST y el operador <->', 'dg-group'),
        '<rect class="dg-layer" style="--c: var(--l-db)" x="400" y="36" width="350" height="128" rx="8"/>',
        lib.text(416, 62, 'ORDER BY pos <-> punto LIMIT 5', 'dg-tiny dg-mono'),
        lib.text(416, 88, 'recorre el árbol desde las cajas más', 'dg-small'),
        lib.text(416, 108, 'cercanas y para al tener 5 filas.', 'dg-small'),
        lib.text(416, 142, 'El costo depende sobre todo de k.', 'dg-small'),
    ]
    return g.fig(2, f, 770, 180, 'La consulta ingenua y la que usa el índice',
                 'A la izquierda, ordenar por ST_Distance calcula la distancia a todas las filas. A la derecha, '
                 'ordenar con el operador de distancia recorre el índice GiST y se detiene al juntar k filas.',
                 '\n'.join(b), 'La misma pregunta escrita de dos formas. El resultado es casi el mismo; lo que se '
                 'lee para llegar a él, no.')


def endpoint(method, path, desc, req, res, codes):
    out = (f'<div class="endpoint">\n<div class="ep-head">\n<span class="ep-method" data-m="{method}">{method}</span>\n'
           f'<code class="ep-path">{path}</code>\n</div>\n<p class="ep-desc">{desc}</p>\n<div class="ep-body">\n')
    if req:
        out += '<p class="ep-sec">Request</p>\n' + lib.code('http', req)
    if res:
        out += '<p class="ep-sec">Respuesta</p>\n' + lib.code('json', res)
    lis = ''.join(f'<li><span class="st st--{c[0]}xx">{c}</span><span>{t}</span></li>\n' for c, t in codes)
    return out + f'<p class="ep-sec">Códigos de respuesta</p>\n<ul class="ep-responses">\n{lis}</ul>\n</div>\n</div>\n'


def body(g):
    h = []
    add = h.append
    add(lib.objectives([
        'Guardar puntos y zonas con <code>geography</code>, sin confundir longitud con latitud, y responder en metros.',
        'Traer los <em>k</em> más cercanos con <code>&lt;-&gt;</code> y todo lo que hay en un radio con <code>ST_DWithin</code>, comprobando con <code>EXPLAIN</code> que se usa el índice GiST.',
        'Decidir en qué zona cae un punto con <code>ST_Covers</code>, y saber por qué no <code>ST_Contains</code>.',
        'Llevar posiciones que cambian cada dos segundos a Redis GEO y sacar del mapa a quien dejó de reportar.',
        'Escribir el recorrido en PostgreSQL en lotes, idempotentes, y decir exactamente qué se pierde si el proceso muere.',
    ]))

    add('<h2 id="excusa">La excusa</h2>\n')
    add('<p>Una app de pedidos necesita contestar "¿quién está cerca?". La pregunta tiene dos versiones que parecen '
        'iguales y no lo son. "¿Qué farmacias tengo cerca?" consulta datos que cambian pocas veces al año. "¿Qué '
        'repartidor tengo cerca?" consulta datos que cambian mientras la respuesta viaja. Si tratas las dos igual, o '
        'pagas una escritura en disco por cada paso de cada repartidor, o guardas en memoria algo que tenía que '
        'sobrevivir a un reinicio.</p>\n')
    add('<p>Con 200 repartidores que reportan cada 2 segundos son 200 / 2 = 100 posiciones por segundo, unas '
        '8&#8239;640&#8239;000 al día (100 × 86&#8239;400). Escritas de a una son 100 transacciones por segundo solo '
        'para guardar recorridos. Juntadas en un lote por segundo es una transacción por segundo con unas 100 filas.</p>\n')
    add(arch(g))
    add('<p>Y la consulta de los más cercanos, escrita como sale primero, mide la distancia a todo lo que hay en '
        'la tabla antes de quedarse con cinco filas. Un <dfn data-term="btree">B-tree</dfn> no ayuda: ordena en una '
        'dimensión, y la cercanía en un mapa tiene dos '
        '(<a href="../modules/m05-bases-de-datos.html#indices-tipos">tipos de índice, en M05</a>).</p>\n')
    add(naive(g))

    add('<h2 id="endpoints">Los endpoints</h2>\n')
    add(lib.table(['Método y ruta', 'Qué hace', 'Quién contesta'], [
        ['<span class="ep-method" data-m="GET">GET</span><code>/api/places/nearest</code>', 'Los <em>k</em> lugares más cercanos.', 'PostGIS'],
        ['<span class="ep-method" data-m="GET">GET</span><code>/api/places/within</code>', 'Los lugares dentro de un radio en metros.', 'PostGIS'],
        ['<span class="ep-method" data-m="GET">GET</span><code>/api/zones/at</code>', 'En qué zonas cae un punto.', 'PostGIS'],
        ['<span class="ep-method" data-m="PUT">PUT</span><code>/api/drivers/{id}/position</code>', 'Un repartidor reporta dónde está.', 'Redis y el buffer'],
        ['<span class="ep-method" data-m="DELETE">DELETE</span><code>/api/drivers/{id}/position</code>', 'Un repartidor se desconecta.', 'Redis'],
        ['<span class="ep-method" data-m="GET">GET</span><code>/api/drivers/nearby</code>', 'Los repartidores activos en un radio.', 'Redis; si no contesta, PostGIS'],
        ['<span class="ep-method" data-m="GET">GET</span><code>/api/drivers/{id}/track</code>', 'Las últimas posiciones guardadas.', 'PostGIS'],
        ['<span class="ep-method" data-m="GET">GET</span><code>/api/history/stats</code>', 'Contadores del escritor por lotes.', 'La memoria de la app'],
    ]).replace('<table class="t">', '<table class="t pj-ep">'))
    add('<p>En todas las rutas, los parámetros se llaman <code>lat</code> y <code>lon</code>, con su nombre. El orden '
        'de las coordenadas es un detalle de la base y de Redis, no de quien llama.</p>\n')
    add(endpoint('GET', '/api/places/nearest?lat=4.65&lon=-74.06&k=3',
                 'Ordena por distancia y devuelve los primeros <code>k</code> (1 a 50, por defecto 5). '
                 '<code>/api/places/within</code> es igual, con <code>radius</code> en metros (1 a 5&#8239;000) y '
                 '<code>limit</code> en lugar de <code>k</code>.',
                 None,
                 '[{"id": …, "name": "Lugar …", "category": "farmacia", "meters": …},\n'
                 ' {"id": …, "name": "Lugar …", "category": "tienda",   "meters": …}]',
                 [('200', 'Una lista, quizá vacía.'), ('400', 'Falta <code>lat</code> o <code>lon</code>, o algo fuera de rango.'),
                  ('422', 'El punto cae fuera de la zona de servicio, que casi siempre significa coordenadas invertidas.')]))
    add(endpoint('PUT', '/api/drivers/{id}/position',
                 'Guarda la posición de ahora en Redis y la mete en el buffer del historial. La hora la pone el servidor.',
                 'PUT /api/drivers/7/position HTTP/1.1\nHost: localhost:8080\nContent-Type: application/json\n\n'
                 '{"lat": 4.6501, "lon": -74.0602}',
                 '{"driverId": 7, "live": true, "history": true}',
                 [('202', 'Aceptada. <code>live</code> dice si quedó en Redis e <code>history</code>, si entró al buffer.'),
                  ('400', 'Cuerpo inválido.'), ('422', 'Fuera de la zona de servicio.'),
                  ('503', 'Ni Redis ni el buffer la aceptaron: el cliente puede reintentar con la siguiente posición.')]))
    add(endpoint('GET', '/api/drivers/nearby?lat=4.65&lon=-74.06&radius=1000&limit=10',
                 'Los repartidores que reportaron en los últimos 15 segundos, del más cercano al más lejano. '
                 '<code>source</code> dice de dónde salió la respuesta.',
                 None,
                 '{"source": "redis", "drivers": [{"driverId": 7, "meters": …}, {"driverId": 31, "meters": …}]}',
                 [('200', 'Con <code>source: "postgres"</code> si Redis no contestó.'), ('422', 'Fuera de la zona de servicio.')]))

    add('<h2 id="dependencias">Dependencias</h2>\n')
    add(lib.table(['Dependencia', 'Para qué'], [
        ['<code>spring-boot-starter-webmvc</code>, <code>spring-boot-starter-validation</code>', 'La API, <code>@DecimalMin</code> y <code>@Max</code> en coordenadas y radios, y los errores con ProblemDetail.'],
        ['<code>spring-boot-starter-jdbc</code>, <code>spring-boot-starter-flyway</code>, <code>flyway-database-postgresql</code>, <code>postgresql</code>', '<code>JdbcClient</code> y <code>JdbcTemplate.batchUpdate</code> sobre SQL escrito a mano. Las funciones de PostGIS viven en el SQL: no hace falta ninguna librería espacial en Java.'],
        ['<code>spring-boot-starter-data-redis</code>', '<code>StringRedisTemplate</code> sobre Lettuce: tres scripts de Lua y los conjuntos ordenados.'],
        ['<code>spring-boot-starter-webmvc-test</code>, <code>spring-boot-testcontainers</code>, <code>testcontainers-postgresql</code> (test)', 'MockMvc y un PostGIS y un Redis de verdad. El Redis es un <code>GenericContainer</code>.'],
    ]))
    add(lib.callout('tradeoff', 'Trade-off', '<p>Sin Hibernate Spatial ni JTS. Con ellos tendrías tipos <code>Point</code> '
        'en Java y consultas en JPQL; a cambio, el operador <code>&lt;-&gt;</code> y los <code>::geography</code> '
        'quedarían escondidos detrás de una capa, y son justo lo que esta guía quiere que veas.</p>'))
    add('<p>Versiones verificadas el 28 de diciembre de 2026 en Maven Central, Docker Hub y el repositorio de cada '
        'imagen <span class="badge badge--doc">Documentado</span>: Spring Boot 4.1.4 (la línea 4.1 de las demás '
        'guías; ya existe la 4.2, que no se usa aquí), que fija Testcontainers 2.0.5, el driver de PostgreSQL 42.7.15 '
        'y Flyway 12.4.0; <code>postgis/postgis:18-3.7</code> (PostgreSQL 18 con PostGIS 3.7), '
        '<code>redis:8.10</code>, <code>edoburu/pgbouncer:v1.26.2-p0</code> y <code>eclipse-temurin:25-jre</code>. '
        'La imagen de PostGIS se publica solo para <code>amd64</code> '
        '<span class="badge badge--doc">Documentado</span>: en una Mac con chip ARM corre emulada y más lenta.</p>\n')
    add(g.solution('Ver el pom.xml completo', g.file('pom.xml')))

    add('<h2 id="infraestructura">La infraestructura</h2>\n')
    add('<p>Todo corre en Docker Compose: hace falta Java 25, Maven y Docker. Crea el proyecto con Spring '
        'Initializr, como en <a href="a00-laboratorio.html">A00</a>, y reemplaza el pom por el de arriba. Los scripts '
        'son de shell: en Windows, córrelos en Git Bash. Así queda el proyecto:</p>\n')
    add(lib.code('bash',
                 'a17-cerca/\n'
                 '├── pom.xml, compose.yaml, Dockerfile, .gitignore, .gitattributes\n'
                 '├── src/main/java/lab/cerca/   CercaApplication, AppProps\n'
                 '│   ├── geo/                   GeoPoint, ServiceArea, OutOfAreaException\n'
                 '│   ├── places/                NearbyPlace, Zone, PlaceRepository, PlaceController\n'
                 '│   ├── drivers/               LiveDrivers, GhostSweeper, DriverRepository, DriverService,\n'
                 '│   │                          DriverController, Nearby, NearbyDriver, TrackPoint, Accepted\n'
                 '│   ├── history/               Position, PositionWriter, PositionStore, BatchWriter,\n'
                 '│   │                          ParallelBatchWriter, HistoryConfig\n'
                 '│   └── web/                   ApiErrors, HealthController\n'
                 '├── src/main/resources/        application.yaml, db/migration/V1 y V2, redis/*.lua\n'
                 '├── src/test/java/lab/cerca/   IntegrationTest, TestcontainersConfig, MutableClock y las pruebas\n'
                 '└── scripts/                   psql.sh, sembrar.sql, mover.sh'))
    add(g.file('compose.yaml'))
    add('<dl class="pj-why">\n'
        '<div><dt>Puertos solo en 127.0.0.1</dt><dd>Docker publica en todas las interfaces si no le dices otra cosa. Con el prefijo, ninguna otra máquina de tu red llega a la base ni a Redis. Las contraseñas <code>app</code> son de laboratorio y solo tienen sentido así.</dd></div>\n'
        '<div><dt>Un healthcheck por servicio</dt><dd>La app espera a PgBouncer y a Redis, y PgBouncer a PostgreSQL. El de PostgreSQL pregunta por TCP porque la imagen arranca un servidor temporal, solo por socket, mientras crea las extensiones.</dd></div>\n'
        '<div><dt>El volumen en /var/lib/postgresql</dt><dd>Desde PostgreSQL 18 la imagen oficial declara ahí el volumen, no en <code>/var/lib/postgresql/data</code> <span class="badge badge--doc">Documentado</span>.</dd></div>\n'
        '<div><dt>Redis sin persistencia</dt><dd>Guarda dónde está cada repartidor ahora. Si se reinicia, vuelve a llenarse con la siguiente ronda de reportes; guardar en disco una foto vieja solo agregaría fantasmas.</dd></div>\n'
        '</dl>\n')
    add(g.file('Dockerfile', 'dockerfile'))
    add(lib.code('bash', g.src('.gitignore'), '.gitignore'))
    add(lib.code('bash', g.src('.gitattributes'), '.gitattributes'))
    add('<p><code>.gitattributes</code> evita que Git en Windows convierta los finales de línea de los scripts: '
        'dentro de Linux, un <code>\\r</code> al final de cada línea los rompe.</p>\n')
    add(g.file('src/main/resources/application.yaml'))
    add('<p>Cada experimento de esta guía es una variable de entorno delante de <code>docker compose up</code>: no '
        'tienes que tocar ningún archivo para romper nada.</p>\n')
    return ''.join(h)
