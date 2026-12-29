# Paso a paso, pasos 1 a 4: servicios, esquema, lugares cercanos y geocercas.
import lib


def boot(g):
    f = 'fa173'
    b = [
        lib.box(20, 24, 140, 56, 'postgres', 'pg_isready', 'db'),
        lib.box(210, 24, 140, 56, 'pgbouncer', 'pg_isready', 'queue'),
        lib.box(210, 100, 140, 56, 'redis', 'redis-cli ping', 'cache'),
        lib.box(420, 62, 150, 56, 'app: Flyway', 'V1, V2', 'service'),
        lib.box(620, 62, 130, 56, '/health 200', 'lista', 'service'),
        lib.edge(f, 'M162 52 H206'),
        lib.edge(f, 'M352 52 H386 V78 H416'),
        lib.edge(f, 'M352 128 H386 V104 H416'),
        lib.edge(f, 'M572 90 H616'),
        lib.text(385, 180, 'Cada flecha es un depends_on con condition: service_healthy.', 'dg-small', 'middle'),
    ]
    return g.fig(3, f, 770, 196, 'El orden de arranque',
                 'PostgreSQL arranca primero; PgBouncer espera a que responda. La aplicación espera a PgBouncer y a '
                 'Redis, aplica las migraciones y recién entonces responde 200 en /health.', '\n'.join(b),
                 'Nadie arranca antes de que su dependencia conteste de verdad.')


def lonlat(g):
    f = 'fa174'
    b = [
        lib.text(20, 24, 'Como se escribe: latitud, longitud', 'dg-group'),
        '<rect class="dg-box" x="20" y="36" width="340" height="50" rx="8"/>',
        lib.text(190, 66, '(4.65, -74.06)  Bogotá', 'dg-label dg-mono', 'middle'),
        lib.text(20, 118, 'Como lo pide la base: X, Y = longitud, latitud', 'dg-group'),
        '<rect class="dg-layer" style="--c: var(--l-db)" x="20" y="130" width="340" height="50" rx="8"/>',
        lib.text(190, 160, 'ST_MakePoint(-74.06, 4.65)', 'dg-label dg-mono', 'middle'),
        '<rect class="dg-warnbox" x="410" y="36" width="340" height="144" rx="8"/>',
        lib.text(426, 62, 'Invertidas: ST_MakePoint(4.65, -74.06)', 'dg-tiny dg-mono'),
        lib.text(426, 90, 'longitud 4.65, latitud -74.06: un punto', 'dg-small'),
        lib.text(426, 110, 'válido, cerca de la Antártida.', 'dg-small'),
        lib.text(426, 140, 'Ni el tipo ni el rango lo detectan.', 'dg-small'),
        lib.text(426, 162, 'Solo la zona de servicio.', 'dg-small'),
    ]
    return g.fig(4, f, 770, 196, 'El orden de las coordenadas',
                 'La gente escribe latitud y después longitud. PostGIS y Redis piden longitud primero. Invertidas, '
                 'las coordenadas de Bogotá siguen siendo un punto válido del planeta.', '\n'.join(b),
                 'El error no da ningún aviso: en Bogotá, las dos coordenadas invertidas siguen dentro de los rangos '
                 'válidos.')


def tables(g):
    f = 'fa175'

    def tab(x, y, name, rows, layer='db'):
        out = [f'<rect class="dg-layer" style="--c: var(--l-{layer})" x="{x}" y="{y}" width="230" height="{36 + 18 * len(rows)}" rx="8"/>',
               lib.text(x + 12, y + 22, name, 'dg-group')]
        for i, r in enumerate(rows):
            out.append(lib.text(x + 12, y + 44 + 18 * i, r, 'dg-tiny dg-mono'))
        return ''.join(out)

    b = [
        tab(20, 16, 'places', ['id  PK', 'name, category', 'pos  geography(Point)', 'GiST (pos)']),
        tab(20, 146, 'zones', ['id  PK', 'name', 'area  geography(Polygon)', 'GiST (area)']),
        tab(260, 16, 'drivers', ['id  PK', 'name']),
        tab(520, 16, 'driver_last', ['driver_id  PK, FK', 'pos  geography(Point)', 'recorded_at', 'GiST (pos)']),
        tab(520, 146, 'driver_history', ['driver_id  PK, FK', 'recorded_at  PK', 'pos  geography(Point)']),
    ]
    b += [
        '<path class="dg-edge" d="M520 52 H492" marker-end="url(#fa175a)"/>',
        '<path class="dg-edge" d="M520 180 H505 V68 H492" marker-end="url(#fa175a)"/>',
    ]
    return g.fig(5, f, 770, 276, 'Las cinco tablas',
                 'places y zones guardan puntos y polígonos con índices GiST. driver_last tiene una fila por '
                 'repartidor con su última posición, y driver_history una fila por cada posición. Las dos apuntan a '
                 'drivers.', '\n'.join(b),
                 'Lo que no se mueve (lugares y zonas), lo que se sobrescribe (<code>driver_last</code>) y lo que '
                 'solo crece (<code>driver_history</code>).')


def gist(g):
    f = 'fa176'
    b = [
        lib.text(20, 22, 'Puntos en el mapa, agrupados en cajas', 'dg-group'),
        '<rect class="dg-box" x="20" y="34" width="340" height="190" rx="8"/>',
        '<rect class="dg-frame" x="36" y="50" width="140" height="80" rx="4"/>',
        '<rect class="dg-frame" x="190" y="118" width="154" height="92" rx="4"/>',
        lib.text(44, 66, 'caja A', 'dg-tiny'),
        lib.text(198, 134, 'caja B', 'dg-tiny'),
    ]
    for x, y in ((60, 90), (100, 112), (150, 80), (215, 160), (270, 190), (320, 150)):
        b.append(f'<circle class="dg-arrow" cx="{x}" cy="{y}" r="4"/>')
    b += [
        '<circle class="dg-warnbox" cx="122" cy="96" r="7"/>',
        lib.text(122, 150, 'tú', 'dg-tiny', 'middle'),
        lib.text(400, 22, 'El árbol GiST', 'dg-group'),
        lib.box(515, 40, 120, 44, 'raíz', None, 'db'),
        lib.box(430, 130, 120, 44, 'caja A', None, 'db'),
        lib.box(600, 130, 120, 44, 'caja B', None, 'db'),
        lib.edge(f, 'M545 86 L495 126'),
        lib.edge(f, 'M605 86 L655 126'),
        lib.text(490, 196, 'se abre primero', 'dg-tiny', 'middle'),
        lib.text(660, 196, 'quizá ni se abre', 'dg-tiny', 'middle'),
        lib.text(400, 224, 'Para k = 1 basta abrir A si B queda más lejos.', 'dg-small'),
    ]
    return g.fig(6, f, 770, 240, 'Cómo un índice GiST encuentra los más cercanos',
                 'Los puntos se agrupan en cajas y el árbol guarda la caja de cada rama. Para los más cercanos se '
                 'abren primero las cajas a menor distancia, y las que están más lejos que los resultados ya '
                 'encontrados no se abren.', '\n'.join(b),
                 'El índice no guarda distancias: guarda cajas. La distancia a una caja es un piso de la distancia a '
                 'todo lo que contiene.')


def covers(g):
    f = 'fa177'
    b = []
    for x, lab, inside, edge_ in ((20, 'ST_Contains (geometry)', 'dentro: sí', 'en el borde: no'),
                                  (400, 'ST_Covers (geometry y geography)', 'dentro: sí', 'en el borde: sí')):
        b += [
            lib.text(x, 22, lab, 'dg-group'),
            f'<rect class="dg-layer" style="--c: var(--l-db)" x="{x}" y="36" width="200" height="110" rx="4"/>',
            f'<circle class="dg-arrow" cx="{x + 90}" cy="90" r="5"/>',
            f'<circle class="dg-warnbox" cx="{x + 200}" cy="90" r="7"/>',
            lib.text(x + 90, 112, inside, 'dg-tiny', 'middle'),
            lib.text(x + 214, 94, edge_, 'dg-tiny'),
        ]
    b.append(lib.text(20, 172, 'La diferencia es solo el borde; la que además acepta geography es ST_Covers.', 'dg-small'))
    return g.fig(7, f, 770, 188, 'ST_Contains contra ST_Covers',
                 'ST_Contains no cuenta un punto que cae justo en el borde del polígono y solo existe para geometry. '
                 'ST_Covers sí lo cuenta y tiene versión para geography.', '\n'.join(b),
                 'La documentación de PostGIS recomienda <code>ST_Covers</code>: definición más simple y sin la '
                 'rareza del borde.')


def body(g):
    h = []
    add = h.append
    add('<h2 id="paso-a-paso">Paso a paso</h2>\n')

    add('<h3 id="paso-servicios">Paso 1. Los servicios</h3>\n')
    add('<p>Con el <code>compose.yaml</code>, el <code>Dockerfile</code> y el <code>application.yaml</code> de arriba '
        'ya tienes la infraestructura. Antes de escribir Java, levanta solo la base, el pooler y Redis:</p>\n')
    add(lib.code('bash', 'docker compose up -d postgres pgbouncer redis\ndocker compose ps'))
    add('<p>Los tres tienen que aparecer como <code>healthy</code>. La aplicación llega a PostgreSQL por PgBouncer en '
        '<a href="../modules/m05-bases-de-datos.html#pool">modo transaction</a>; Flyway va directo, porque las '
        'migraciones usan cosas que viven en la sesión.</p>\n')
    add(boot(g))
    add(g.why('<code>postgis/postgis</code> en lugar de instalar la extensión sobre <code>postgres</code>: la imagen ya trae las librerías de la misma versión.',
              'Una base especializada en geografía. PostGIS comparte transacciones, claves foráneas y copias de seguridad con el resto de tus datos.',
              'El paso de una versión mayor de PostgreSQL o de PostGIS no es cambiar el tag: el volumen guarda el formato anterior. En el laboratorio, <code>docker compose down -v</code> y a empezar de nuevo.'))
    add(g.java('CercaApplication'))
    add(g.java('AppProps'))

    add('<h3 id="paso-postgis">Paso 2. El esquema: geography y longitud primero</h3>\n')
    add('<p>PostGIS tiene dos tipos para lo mismo. <code>geometry</code> trata las coordenadas como un plano: las '
        'distancias salen en la unidad de las coordenadas, que con latitud y longitud son grados, y un grado de '
        'longitud no mide lo mismo en Bogotá que en Oslo. <code>geography</code> las trata como puntos sobre la '
        'Tierra: las distancias salen en metros <span class="badge badge--doc">Documentado</span>.</p>\n')
    add(lonlat(g))
    add(g.file('src/main/resources/db/migration/V1__cerca.sql'))
    add(tables(g))
    add(g.why('<code>geography(Point, 4326)</code>. 4326 es el sistema WGS&#8239;84, el de los GPS.',
              '<code>geometry</code> con una proyección local en metros. Es más rápida y tiene muchas más funciones, pero sirve para una ciudad o una región, y hay que transformar al entrar y al salir.',
              'El <code>CHECK</code> convierte a <code>geometry</code> solo para leer X e Y. Fíjate que cuida <code>places</code>: las tablas de repartidores se protegen en la API, y el paso 7 muestra qué hace el escritor cuando una fila no entra.'))
    add(g.file('src/main/resources/db/migration/V2__datos.sql'))
    add('<p>Los lugares no van en una migración, para que las pruebas empiecen con la tabla vacía. Se siembran con un '
        'script cuando la aplicación ya creó las tablas, en el paso 9:</p>\n')
    add(g.file('scripts/sembrar.sql'))
    add(g.file('scripts/psql.sh'))

    add('<h3 id="paso-cercanos">Paso 3. Los más cercanos y lo que hay en un radio</h3>\n')
    add('<p>Son dos preguntas distintas. "Los 5 más cercanos" siempre devuelve 5, aunque el quinto esté a 3 km. "Todo '
        'a menos de 500 m" puede devolver ninguno o mil. La primera se escribe con el operador de distancia '
        '<code>&lt;-&gt;</code> en el <code>ORDER BY</code> y la segunda, con <code>ST_DWithin</code> en el '
        '<code>WHERE</code>. Las dos usan el índice GiST.</p>\n')
    add(gist(g))
    add('<p>Tres detalles de <code>&lt;-&gt;</code> que la documentación dice y que se pasan por alto '
        '<span class="badge badge--doc">Documentado</span>: el índice solo entra cuando el operador está en el '
        '<code>ORDER BY</code>; uno de los dos lados tiene que ser una constante, no el resultado de una subconsulta '
        'o una CTE; y con <code>geography</code> ordena midiendo sobre una esfera, mientras que '
        '<code>ST_Distance</code> mide sobre el elipsoide. Por eso, entre dos lugares casi a la misma distancia, el '
        'número <code>meters</code> podría no salir estrictamente creciente.</p>\n')
    add(g.java('geo/GeoPoint'))
    add(g.java('geo/ServiceArea'))
    add(g.java('geo/OutOfAreaException'))
    add(g.java('places/NearbyPlace'))
    add(g.java('places/PlaceRepository'))
    add(g.java('places/PlaceController'))
    add(g.why('Un <dfn data-term="query-planner">planner</dfn> que use el índice se consigue escribiendo la consulta como el índice la entiende, y se comprueba con <a href="../modules/m05-bases-de-datos.html#indices-explain">EXPLAIN</a>.',
              '<code>WHERE ST_Distance(pos, punto) &lt; 500</code> y <code>ORDER BY ST_Distance(pos, punto)</code>. Dan el mismo resultado leyendo toda la tabla.',
              'Un filtro selectivo junto al <code>ORDER BY</code>, como <code>WHERE category = \'farmacia\'</code>, obliga al índice a seguir abriendo cajas hasta juntar <em>k</em> que lo cumplan. Con una categoría rara puede recorrerlo casi entero; ahí conviene un índice parcial por categoría.'))

    add('<h3 id="paso-geocercas">Paso 4. Geocercas: en qué zona estoy</h3>\n')
    add('<p>Una geocerca es un polígono con nombre. "¿En qué zona cae este punto?" decide la tarifa, el equipo que '
        'atiende o si hay cobertura. Ya está escrita: es <code>ZONES_AT</code> en <code>PlaceRepository</code>, y su '
        'ruta es <code>/api/zones/at</code>.</p>\n')
    add(g.java('places/Zone'))
    add(covers(g))
    add('<p>Los lados de un polígono <code>geography</code> son arcos de círculo máximo, el camino más corto sobre la '
        'esfera, no líneas de latitud constante. En una zona de unos kilómetros la diferencia es mínima, pero un punto '
        'que creías exactamente en el borde puede caer de un lado. Por eso las pruebas usan puntos claramente dentro '
        'o fuera.</p>\n')
    add(g.why('<code>ST_Covers</code> sobre <code>geography</code>, con su índice GiST.',
              '<code>ST_Contains(area::geometry, punto::geometry)</code>: funciona, pero la conversión deja sin usar el índice de la columna <code>geography</code> salvo que crees otro sobre la expresión.',
              'Zonas que se superponen o dejan huecos. La consulta devuelve todas las que cubren el punto; decidir cuál gana es una regla del negocio, y conviene escribirla antes de que dos zonas cobren distinto.'))
    return ''.join(h)
