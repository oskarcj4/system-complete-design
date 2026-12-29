"""Decisiones, comprobación, hilos, repositorio y conexiones."""
from a16_base import *


def parte():
    o = []
    a = o.append
    a('<h2 id="decisiones">Decisiones guiadas</h2>\n<p>Ocho decisiones sobre el buscador que acabas de construir.</p>\n<div data-exercise="a16-busqueda"></div>\n')

    a('<h2 id="comprueba">Cómo comprobar que funciona</h2>\n')
    a('<h3 id="comprueba-pruebas">Las pruebas</h3>\n')
    a('<p>Las pruebas levantan un PostgreSQL y un Elasticsearch con Testcontainers, así que solo necesitan Docker. El relay está apagado y cada prueba lo llama cuando quiere: sin esperas fijas y sin resultados que dependan del reloj.</p>\n')

    def mapa(f):
        cols = [('BusquedaTest', ['acentos, erratas,', 'borrado, prefijo,', 'sinónimos']),
                ('RelayTest', ['outbox, caído,', 'repetido, desorden,', 'rechazo']),
                ('ReindexadoTest', ['escrituras en medio,', 'relleno roto,', 'volver atrás']),
                ('BusquedaHttpTest', ['caída a PG,', 'límites, token']),
                ('ConcurrenciaTest', ['hilos a la vez', '(la versión', 'con hilos)'])]
        return [caja(20 + i * 148, 20, 136, 96, t, ls, 'service') for i, (t, ls) in enumerate(cols)]
    a(fig(dibujo(130, 'Qué cubre cada clase de prueba', 'BusquedaTest compara los dos motores; RelayTest las fallas de entrega; ReindexadoTest el cambio de índice; BusquedaHttpTest la api; ConcurrenciaTest los hilos.', mapa),
          'Cinco clases, una por preocupación.'))
    a(archivo('src/test/resources/roles.sql', 'sql'))
    a(java('Contenedores', test=True))
    a(java('Integracion', test=True))
    a(java('BusquedaTest', 'Ver BusquedaTest.java', test=True))
    a(java('RelayTest', 'Ver RelayTest.java', test=True))
    a(java('ReindexadoTest', 'Ver ReindexadoTest.java', test=True))
    a(java('BusquedaHttpTest', 'Ver BusquedaHttpTest.java', test=True))
    a(codigo('shell', './mvnw test'))
    a('<p>Las cinco clases tienen que quedar en verde, incluida <code>ConcurrenciaTest</code>, que copias en <a href="#hilos">la versión con hilos</a>. Hasta entonces, el proyecto compila sin ella. La primera corrida descarga las imágenes.</p>\n')

    a('<h3 id="comprueba-carga">Carga: los dos motores con la misma mezcla</h3>\n')
    a('<p>La simulación manda la misma mezcla de búsquedas a un motor o al otro. No hay números que comparar de antemano: dependen de tu máquina. Anota el p50, el p95 y el p99 de cada corrida con las mismas 20 000 recetas.</p>\n')

    def carga(f):
        return [caja(20, 50, 150, 66, 'Gatling', ['50 por segundo', '60 s'], 'client'),
                flecha(f, 'M172 83 H216'), caja(220, 50, 130, 66, 'api', ['/buscar'], 'service'),
                flecha(f, 'M352 70 L466 40', '-Dmotor=pg', 400, 40), flecha(f, 'M352 96 L466 128', '-Dmotor=es', 400, 140),
                caja(470, 14, 140, 52, 'PostgreSQL', [], 'db'), caja(470, 104, 140, 52, 'Elasticsearch', [], 'db'),
                lib.text(640, 45, 'tu p99: ___', 'dg-label'), lib.text(640, 135, 'tu p99: ___', 'dg-label')]
    a(fig(dibujo(170, 'La prueba de carga', 'Gatling envía 50 búsquedas por segundo durante 60 segundos a la api, que responde con PostgreSQL o con Elasticsearch según el parámetro. Anotas el p99 de cada una.', carga),
          'Una variable por corrida: cambia el motor y deja todo lo demás igual.'))
    a(archivo('src/test/java/lab/recetas/carga/BusquedaSimulation.java', 'java'))
    a(codigo('shell', '''
./mvnw gatling:test -Dgatling.simulationClass=lab.recetas.carga.BusquedaSimulation -Dmotor=pg
./mvnw gatling:test -Dgatling.simulationClass=lab.recetas.carga.BusquedaSimulation -Dmotor=es'''))
    a(porque(
        'Carga abierta, con llegadas fijas: si el motor se atrasa, las peticiones se acumulan como en la vida real.',
        'Usuarios en bucle cerrado, que bajan la carga solos cuando el servidor se pone lento y esconden el problema.',
        'Con la base entera en memoria los dos pueden verse rápidos. Gatling, la api y los dos motores comparten tu máquina: el resultado compara, no promete nada de producción.'))

    # ---- fallas
    a('<h3 id="comprueba-caido">Falla: Elasticsearch caído</h3>\n')
    a(fig(secuencia('Caída y recuperación', 'Con Elasticsearch parado, el alta responde 201 y queda en la outbox, la búsqueda responde desde PostgreSQL y al volver el servidor el relay vacía la cola.',
                    [('tu', 'tú'), ('api', 'api'), ('pg', 'PostgreSQL'), ('es', 'Elasticsearch')],
                    [('cut', 'docker compose stop elasticsearch'),
                     ('tu', 'api', 'POST /recetas', 'req'),
                     ('api', 'pg', 'receta + evento', 'req'),
                     ('api', 'tu', '201', 'res'),
                     ('tu', 'api', 'GET /buscar', 'req'),
                     ('api', 'es', 'falla', 'fail'),
                     ('api', 'tu', '200 degradado', 'res'),
                     ('cut', 'docker compose start elasticsearch'),
                     ('api', 'es', 'bulk de lo pendiente', 'async')]),
          'Nadie pierde una receta; la búsqueda solo ordena peor mientras tanto.'))
    a(codigo('shell', '''
docker compose stop elasticsearch
curl -sS -H 'Content-Type: application/json' localhost:8080/recetas \\
  -d '{"titulo":"Budín de prueba","ingredientes":["pan","leche"],"pasos":"Hornear.","dieta":"vegetariana","minutos":50}'
scripts/buscar.sh "budin"                # motor "pg", degradado true
scripts/admin.sh estado                  # pendientes 1, sin intentos gastados
docker compose start elasticsearch       # espera a "healthy"
scripts/admin.sh estado                  # pendientes 0
scripts/buscar.sh "budin"                # motor "es"'''))
    a('<p><b>Por qué importa:</b> un buscador es casi siempre secundario. Que se caiga no puede impedir publicar.</p>\n')

    a('<h3 id="comprueba-desorden">Falla: el evento repetido o en desorden</h3>\n')

    def repetido(f):
        return [caja(20, 20, 210, 66, 'evento repetido', ['la misma versión'], 'queue'), flecha(f, 'M232 53 H296'),
                caja(300, 20, 180, 66, 'índice: v3', ['llega v3'], 'db'), flecha(f, 'M482 53 H546', '409', 514, 45),
                caja(550, 20, 200, 66, 'sin cambios', ['y el evento se borra'], cls='dg-ok'),
                caja(20, 110, 210, 66, 'evento atrasado', ['una versión menor'], 'queue'), flecha(f, 'M232 143 H296'),
                caja(300, 110, 180, 66, 'índice: v5', ['llega v4'], 'db'), flecha(f, 'M482 143 H546', '409', 514, 135),
                caja(550, 110, 200, 66, 'sigue la v5', [], cls='dg-ok')]
    a(fig(dibujo(190, 'Repetido y en desorden', 'Un evento con la misma versión o con una versión menor recibe 409 y no cambia el documento.', repetido),
          'Los dos casos terminan igual: 409, y el relay borra el evento.'))
    a(codigo('shell', '''
# Reencola a mano la receta 1 tres veces: el índice no tiene que cambiar.
docker compose exec -T postgres psql -U app -d app \\
  -c "INSERT INTO outbox_busqueda (receta_id) SELECT 1 FROM generate_series(1, 3)"
. scripts/lib.sh
curl -sS -u "elastic:$ELASTIC_PASSWORD" 'localhost:9201/recetas/_doc/1?pretty'   # la misma "_version"'''))
    a('<p>La prueba del orden invertido es <code>unaVersionViejaQueLlegaTardeSeDescarta</code>. Para verla a mano, cambia <code>VersionType.External</code> por una escritura sin versión y corre las pruebas: tiene que fallar.</p>\n')

    a('<h3 id="comprueba-mapping">Falla: el mapping cambió</h3>\n')

    def mapping(f):
        return [caja(20, 20, 220, 80, 'campo nuevo en Java', ['el documento trae', '"calorias"'], 'service'), flecha(f, 'M242 60 H286'),
                caja(290, 20, 200, 80, 'mapping strict', ['400, el evento', 'espera y reintenta'], cls='dg-bad'), flecha(f, 'M492 60 H536'),
                caja(540, 20, 210, 80, '8 intentos', ['queda en "muertos"', 'el resto sigue'], cls='dg-warnbox'),
                lib.text(20, 128, 'Arreglo: un índice con el campo declarado, reindexar, y POST /admin/reintentar.', 'dg-small')]
    a(fig(dibujo(140, 'Un campo que el índice no conoce', 'Un documento con un campo no declarado recibe 400, reintenta con espera y a los 8 intentos queda en la lista de muertos sin frenar a los demás.', mapping),
          'El error es ruidoso a propósito. Un mapping dinámico lo habría aceptado con un tipo adivinado.'))
    a(codigo('shell', '''
. scripts/lib.sh
# Un campo que no está en el mapping: la respuesta es strict_dynamic_mapping_exception.
curl -sS -u "elastic:$ELASTIC_PASSWORD" -H 'Content-Type: application/json' \\
  localhost:9201/recetas/_doc/999999 -d '{"id":999999,"calorias":300}'
# Cambiar el analizador de un campo que ya existe: el servidor lo rechaza.
curl -sS -u "elastic:$ELASTIC_PASSWORD" -X PUT -H 'Content-Type: application/json' \\
  localhost:9201/recetas/_mapping -d '{"properties":{"titulo":{"type":"text","analyzer":"es_plano"}}}\''''))
    a('<p><b>Por qué importa:</b> los cambios de mapping llegan con los cambios de código. Tienen que romperse en un lugar visible y arreglarse con el reindexado del paso 9.</p>\n')

    # ---- hilos
    a('<h2 id="hilos">La versión con hilos</h2>\n')
    a('<p>El relleno del paso 9 va tramo por tramo y espera cada respuesta. Con muchas recetas, casi todo ese tiempo es espera de red, así que varios tramos pueden ir a la vez. Solo cambia esa clase: el relay, el alias y la versión externa quedan igual.</p>\n')

    def lineas(f):
        p = [lib.text(20, 24, 'Secuencial', 'dg-group'), lib.text(20, 104, 'Paralelo, 3 cupos', 'dg-group')]
        for i in range(5):
            x = 150 + i * 118
            p.append(f'<rect class="dg-layer" style="--c: var(--l-service)" x="{x}" y="10" width="112" height="28" rx="5"/>')
            p.append(lib.text(x + 56, 29, f'tramo {i + 1}', 'dg-tiny', 'middle'))
        for fila, tramos in enumerate([[1, 4], [2, 5], [3, None]]):
            for j, t in enumerate(tramos):
                if t:
                    x, y = 150 + j * 118, 66 + fila * 34
                    p.append(f'<rect class="dg-layer" style="--c: var(--l-queue)" x="{x}" y="{y}" width="112" height="28" rx="5"/>')
                    p.append(lib.text(x + 56, y + 19, f'tramo {t}', 'dg-tiny', 'middle'))
        p.append(lib.text(150, 190, 'Con 5 tramos de igual duración: 5 tiempos contra 2. Es un esquema; mide el tuyo.', 'dg-small'))
        return p
    a(fig(dibujo(202, 'Secuencial contra paralelo', 'Cinco tramos en fila tardan cinco unidades. Con tres en vuelo, tardan dos.', lineas),
          'El semáforo pone el tope: más cupos solo ayudan hasta que Elasticsearch o el pool de conexiones se saturan.'))

    def control(f):
        return [caja(20, 20, 170, 66, 'hilo principal', ['corta en tramos'], 'service'), flecha(f, 'M192 53 H236', 'acquire', 214, 45),
                caja(240, 20, 150, 66, 'Semaphore', ['4 cupos'], 'queue'), flecha(f, 'M392 53 H436'),
                caja(440, 20, 150, 66, 'hilos virtuales', ['uno por tramo'], 'service'), flecha(f, 'M592 53 H636', 'bulk', 614, 45),
                caja(640, 20, 110, 66, 'ES', [], 'db'),
                flecha(f, 'M515 88 V120 H315 V90', 'release', 415, 114, True),
                caja(20, 130, 230, 66, 'falla o plazo', ['shutdownNow()'], cls='dg-bad'),
                flecha(f, 'M252 163 H296'), caja(300, 130, 220, 66, 'Reindexador', ['quita destino, borra índice'], cls='dg-warnbox')]
    a(fig(dibujo(210, 'Las piezas del relleno en paralelo', 'El hilo principal pide un cupo al semáforo antes de crear cada tarea. Cada tarea corre en un hilo virtual y libera el cupo al terminar. Ante una falla o el plazo, se cancela todo y el reindexador deshace el índice.', control),
          'Cupo antes de tarea (<dfn data-term="backpressure">backpressure</dfn>), primera falla guardada, plazo total y limpieza.'))
    a(java('admin/RellenoParalelo'))
    a('<h3 id="hilos-fallas">Las fallas de concurrencia, provocadas</h3>\n')
    a(tabla(['Falla', 'Cómo se provoca', 'Qué la evita'], [
        ('Actualización perdida en <code>version</code>', '20 hilos valoran la misma receta con un <code>CountDownLatch</code>.', 'El <code>UPDATE</code> bloquea la fila; la versión llega a 21.'),
        ('Dos relays envían lo mismo', '4 relays sobre 100 eventos.', '<code>SKIP LOCKED</code>.'),
        ('Un lote se pierde el índice nuevo', 'Un relay detenido dentro del lote mientras se agrega un destino.', 'Advisory lock compartido contra exclusivo.'),
        ('Trabajo sin límite', 'Se cuenta cuántos tramos hay a la vez.', 'El semáforo.'),
        ('Falla parcial silenciosa', 'Un tramo rechaza un documento.', 'La primera falla se guarda y el relleno lanza.'),
        ('Cuelgue o deadlock', 'Un índice que nunca responde, con plazo de 2 s.', 'El plazo, y <code>@Timeout</code> en la clase de prueba.'),
    ]))

    def interbloqueo(f):
        return [caja(20, 30, 200, 66, 'relay (lote)', ['lock compartido', '+ filas de la outbox'], 'service'),
                caja(285, 30, 200, 66, 'agregar destino', ['pide exclusivo'], 'service'),
                caja(550, 30, 200, 66, 'otro relay', ['pide compartido'], 'service'),
                flecha(f, 'M282 63 H224', 'espera', 253, 55), flecha(f, 'M546 63 H488', 'espera', 517, 55),
                lib.text(20, 124, 'Es una fila, no un ciclo: el primer relay no necesita nada de los otros para terminar.', 'dg-small')]
    a(fig(dibujo(136, 'Por qué no hay deadlock', 'El que agrega el destino espera al relay en curso, y un segundo relay espera detrás de él. Nadie que tiene un lock espera algo del que está esperando.', interbloqueo),
          'Un <dfn data-term="deadlock">deadlock</dfn> necesita un ciclo de esperas. Aquí las esperas forman una cadena que se resuelve sola.'))
    a(java('ConcurrenciaTest', 'Ver ConcurrenciaTest.java completo', test=True))
    a(codigo('shell', '''
./mvnw test -Dtest=ConcurrenciaTest
# Con la api: activa el relleno en paralelo y compara los tiempos con el secuencial.
sed -i 's/^REINDEX_PARALELO=.*/REINDEX_PARALELO=true/' .env && docker compose up -d api
time scripts/admin.sh construir recetas-paralelo recetas-v2
scripts/admin.sh retirar recetas-paralelo'''))
    a('<h3 id="hilos-comparacion">Las dos versiones, lado a lado</h3>\n')
    a(tabla(['', 'Secuencial', 'Paralelo'], [
        ('Tiempo', 'Suma de todos los tramos.', 'Menor mientras Elasticsearch y el pool den abasto. Mídelo.'),
        ('Carga sobre los demás', 'Una conexión y un bulk a la vez.', 'Hasta 4 de cada uno: compite con las peticiones de la api.'),
        ('Errores', 'El primero corta el bucle.', 'Hay que guardar el primero, cancelar y esperar a los demás.'),
        ('Saturación (429)', 'Falla.', 'Reintenta el tramo con espera creciente; repetir es seguro.'),
        ('Código', 'Un bucle.', 'Semáforo, plazo, cancelación y sus pruebas.'),
    ]))
    a(porque(
        'Hilos virtuales con un semáforo: los hilos son baratos, lo escaso son las conexiones y la capacidad del índice, y eso es lo que se limita.',
        'Un pool fijo de 4 hilos: también limita, pero la cola de tareas crece sin tope. <code>parallelStream()</code>: usa el pool común, compartido con el resto de la JVM, y no tiene plazo. La concurrencia estructurada, que sigue en preview.',
        'La cancelación es cooperativa: <code>shutdownNow()</code> interrumpe, pero una llamada HTTP puede tardar hasta su plazo en enterarse. Por eso el índice a medias se borra después de esperar, y con la autocreación apagada un tramo rezagado no lo resucita.'))

    a('<h2 id="repositorio">Tu repositorio</h2>\n')
    checks = [
        ('verify', 'Las cinco clases de prueba pasan con <code>./mvnw test</code>.'),
        ('semilla', 'Sembraste 20 000 recetas y viste <code>pendientes</code> llegar a 0.'),
        ('comparar', 'Comparaste las primeras posiciones de los dos motores para cinco búsquedas tuyas.'),
        ('caido', 'Con Elasticsearch parado publicaste una receta y la búsqueda respondió degradada.'),
        ('repetido', 'Reencolaste un evento y la <code>_version</code> no cambió.'),
        ('mapping', 'Viste <code>strict_dynamic_mapping_exception</code> y el rechazo del cambio de analizador.'),
        ('alias', 'Activaste <code>recetas-v2</code>, "papa" encontró "patata" y pudiste volver atrás.'),
        ('carga', 'Anotaste el p99 de cada motor con la misma carga.'),
        ('hilos', 'Comparaste el relleno secuencial con el paralelo.'),
    ]
    a('<div class="pj-repo" data-repo="a16">\n<p class="pj-repo-head">Sube el proyecto a un repositorio propio, por ejemplo <code>a16-busqueda</code>, y pega aquí el enlace. Antes de subirlo, comprueba que <code>git status</code> no muestre <code>.env</code>.</p>\n<ul class="pj-checks">\n'
      + ''.join(f'<li data-check="{k}">{t}</li>\n' for k, t in checks) + '</ul>\n</div>\n')

    a('<h2 id="conectar">Cómo conectar</h2>\n')
    con = [
        ('Con A00, el laboratorio', 'La misma división: la aplicación entra por PgBouncer en modo transaction y Flyway va directo. Por eso el lock del reindexado es de transacción y no de sesión.'),
        ('Con A03, caché que aguanta un pico', 'Las búsquedas más repetidas y las sugerencias de dos letras son buenas candidatas a una caché corta. La clave tiene que incluir todos los filtros y el motor.'),
        ('Con A04, primario y réplicas', 'La búsqueda por PostgreSQL puede ir a una réplica: unos segundos de atraso no le hacen daño. El relay no: <code>FOR UPDATE</code> necesita el primario.'),
        ('Con A09, colas e idempotencia', 'Es la misma outbox. Allí el repetido se reconocía con una tabla de procesados; aquí lo reconoce el destino, con la versión. Si tuvieras varios consumidores del mismo evento, ese sería el momento de un broker.'),
        ('Con A10, circuit breaker', 'Ponlo delante de las búsquedas en Elasticsearch: con el circuito abierto, se va directo a PostgreSQL sin pagar el plazo en cada petición.'),
        ('Con A14, observabilidad', 'Las tres señales que importan: eventos pendientes, edad del más viejo y cuántas búsquedas salieron degradadas.'),
    ]
    a('<ul class="pj-connect">\n' + ''.join(f'<li>\n<p class="pj-connect-title">{t}</p>\n<p>{x}</p>\n</li>\n' for t, x in con) + '</ul>\n')
    return ''.join(o)
