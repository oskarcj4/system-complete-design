# Genera proyectos/a24-twitter.html desde borradores/a24src.
# Uso: python borradores/g/a24.py <carpeta-para-el-fragmento>
import json, pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import seqdiag  # noqa: E402,F401  (la copia de este worktree, antes de que lib agregue la suya)
sys.path.insert(0, str(ROOT / 'borradores'))
sys.path.insert(0, str(ROOT / 'borradores' / 'g'))
sys.dont_write_bytecode = True
from lib import E, code, table, why, callout, fail, check_ids, objectives, repo_box, connect  # noqa: E402
import a24_figs as F  # noqa: E402

SRC = ROOT / 'borradores' / 'a24src'
usados = []
LANG = {'.java': 'java', '.xml': 'xml', '.yaml': 'yaml', '.sql': 'sql', '.sh': 'bash'}
J = 'src/main/java/lab/twitter/'
T = 'src/test/java/lab/twitter/'


def archivo(ruta, texto=''):
    """El archivo entero, idéntico a su fuente, precedido de lo que hace."""
    usados.append(ruta)
    nombre = ruta.rsplit('/', 1)[-1]
    lang = LANG.get(pathlib.Path(ruta).suffix) or ('dockerfile' if nombre == 'Dockerfile' else 'ini')
    p = f'<p>{texto}</p>\n' if texto else ''
    return p + code(lang, (SRC / ruta).read_text(encoding='utf-8').rstrip('\n'), ruta)


def h2(i, t):
    return f'<h2 id="{i}">{t}</h2>\n'


def h3(i, t):
    return f'<h3 id="{i}">{t}</h3>\n'


def p(*ts):
    return ''.join(f'<p>{t}</p>\n' for t in ts)


def sh(cmd):
    return code('bash', cmd)


DOC = '<span class="badge badge--doc">Documentado</span>'
REF = '<span class="badge badge--ref">Diseño de referencia</span>'


def m30(a, t='M30'):
    return f'<a href="../modules/m30-twitter.html#{a}">{t}</a>'


b = []
b.append(objectives([
    'Generar ids de 64 bits ordenados por tiempo, con el id de worker alquilado, y decidir qué hacer cuando el reloj retrocede.',
    'Repartir un tweet a las timelines de Redis con una outbox y un stream, de modo que repetir el reparto no cambie nada.',
    'Dejar fuera del reparto a la cuenta famosa y mezclar sus tweets al leer.',
    'Contar likes con write-behind y reparar el contador cuando se pierde.',
    'Provocar cuatro fallas y explicar con las tablas y las claves de Redis qué pasó en cada una.']))

b.append(h2('excusa', 'La excusa'))
b.append(p(
    'Cien cuentas y una famosa. Cada una publica textos cortos y abre una pantalla con lo último de quienes sigue. La consulta directa (un <code>JOIN</code> de follows con tweets ordenado por fecha) funciona con cien cuentas, y es la que hay que evitar cuando las lecturas son mucho más frecuentes que las escrituras.',
    f'La alternativa es repartir al escribir: cada tweet se copia, como id, en la lista de cada seguidor. Eso se rompe con una cuenta seguida por millones, así que las famosas quedan fuera del reparto y se mezclan al leer. Es el diseño híbrido de {m30("hibrido")}, a escala de laboratorio.',
    'Las fronteras: todo corre en tu máquina, los puertos quedan en <code>127.0.0.1</code> y no hay autenticación. La cabecera <code>X-User</code> dice quién llama y cualquiera puede mentir en ella. Este proyecto trata del reparto, no de sesiones (eso es A12).'))
b.append(F.arquitectura())

b.append(h2('endpoints', 'Los endpoints'))
ep = lambda m, r: f'<span class="ep-method" data-m="{m}">{m}</span><code>{r}</code>'
b.append('<div class="table-wrap">\n<table class="t pj-ep">\n<thead><tr><th>Método y ruta</th><th>Qué hace</th><th>Respuestas</th></tr></thead>\n<tbody>\n' + ''.join(
    f'<tr><td>{ep(m, r)}</td><td>{q}</td><td>{c}</td></tr>\n' for m, r, q, c in [
        ('POST', '/api/users', 'Crea una cuenta y devuelve su id.', '201, 400, 409'),
        ('POST', '/api/tweets', 'Publica. El reparto ocurre después.', '201, 400, 404, 503'),
        ('GET', '/api/tweets/{id}', 'Un tweet con sus likes.', '200, 404'),
        ('DELETE', '/api/tweets/{id}', 'Borra un tweet propio.', '204, 404'),
        ('PUT', '/api/follows/{id}', 'Sigue una cuenta.', '204, 404, 409'),
        ('DELETE', '/api/follows/{id}', 'Deja de seguir.', '204'),
        ('GET', '/api/timeline?before=&amp;limit=', 'La timeline, del más nuevo al más viejo.', '200'),
        ('PUT', '/api/tweets/{id}/like', 'Da like. Repetirlo no suma.', '204, 404'),
        ('DELETE', '/api/tweets/{id}/like', 'Quita el like.', '204'),
        ('POST', '/lab/clock?offsetMs=', 'Solo del laboratorio: mueve el reloj del generador.', '200')])
    + '</tbody>\n</table>\n</div>\n')
b.append(p(f'Los ids viajan como texto, porque un número de JavaScript pierde precisión por encima de 2<sup>53</sup> ({m30("api-ids")}). La página siguiente de la timeline se pide con <code>before</code> igual al campo <code>next</code>: un cursor por id, no un número de página.'))

b.append(h2('dependencias', 'Dependencias'))
b.append(table(['Dependencia', 'Para qué'], [
    ['<code>spring-boot-starter-webmvc</code>', 'La API HTTP.'],
    ['<code>spring-boot-starter-validation</code>', 'El largo del texto y del nombre.'],
    ['<code>spring-boot-starter-jdbc</code>', 'SQL a mano con <code>JdbcClient</code>.'],
    ['<code>spring-boot-starter-flyway</code> y <code>flyway-database-postgresql</code>', 'El esquema como migración.'],
    ['<code>postgresql</code>', 'El driver.'],
    ['<code>spring-boot-starter-data-redis</code>', 'Timelines, stream y contadores.'],
    ['<code>commons-pool2</code>', 'El pool de Lettuce para las lecturas con <code>BLOCK</code>.'],
    ['<code>spring-boot-starter-webmvc-test</code>, <code>spring-boot-testcontainers</code>, <code>testcontainers-postgresql</code>', 'Las pruebas, contra PostgreSQL y Redis de verdad.']]))
b.append(p('Versiones, fijadas el 2026-12-28: Spring Boot 4.1.4 sobre Java 25, <code>postgres:18</code>, <code>redis:8.10</code>, <code>edoburu/pgbouncer:v1.26.0-p0</code> y <code>eclipse-temurin:25-jre</code>. En Maven Central ya existe Spring Boot 4.2; este proyecto se queda en la línea 4.1 de las demás guías.'))
b.append(archivo('pom.xml'))

b.append(h2('infraestructura', 'La infraestructura'))
b.append(p('Cinco contenedores: PostgreSQL, PgBouncer en modo transaction, Redis, la api y el worker. La aplicación entra por PgBouncer; Flyway va directo, porque su bloqueo de sesión no sobrevive al modo transaction.'))
b.append(archivo('compose.yaml'))
b.append(archivo('Dockerfile'))
b.append(archivo('src/main/resources/application.yaml'))
b.append(F.tablas())
b.append(archivo('src/main/resources/db/migration/V1__twitter.sql'))
b.append(archivo('.gitignore'))
b.append(archivo('.gitattributes', 'Los scripts se guardan con fin de línea LF, también en Windows: corren con <code>bash</code>.'))
b.append(archivo(J + 'TwitterApplication.java'))
b.append(archivo(J + 'AppProps.java'))

# ------------------------------------------------------------------ pasos
b.append(h2('paso-a-paso', 'Paso a paso'))

b.append(h3('paso-ids', 'Paso 1. Los ids'))
b.append(F.bits())
b.append(why(f'Un Snowflake: 41 bits de milisegundos, 10 de worker y 12 de secuencia ({m30("snowflake")}). Twitter repartía los 10 bits del medio en 5 de datacenter y 5 de máquina; aquí son un solo número. {DOC}',
             'El autoincremental obliga a pasar por una base para cada id. Un UUID aleatorio no se ordena por tiempo.',
             f'Con el reloj atrás podría repetir ids. Se espera si el retroceso es de hasta 5&#8239;ms y se rechaza si es mayor ({m30("snowflake-reloj")}).'))
b.append(archivo(J + 'ids/IdGenerator.java'))
b.append(archivo(J + 'ids/ClockBackwardsException.java'))
b.append(archivo(J + 'ids/Snowflake.java', '<code>next()</code> es <code>synchronized</code>: leer el reloj, decidir la secuencia y guardar <code>lastMs</code> es una sola operación.'))
b.append(archivo(J + 'ids/LabClock.java'))

b.append(h3('paso-lease', 'Paso 2. El id de worker'))
b.append(F.lease())
b.append(why('Un lease en PostgreSQL con vencimiento, que el proceso renueva. La fila guarda <code>last_ms</code>, para que el próximo dueño no emita en un tiempo ya usado.',
             'Una variable de entorno: al copiar el servicio se copia el número.',
             'Un proceso que no logra renovar tiene que dejar de emitir antes de que otro tome su número. Por eso <code>Ids</code> cuenta el plazo desde antes de pedirlo.'))
b.append(archivo(J + 'ids/WorkerIdLease.java'))
b.append(archivo(J + 'ids/IdGeneratorFactory.java', 'El generador se elige con una propiedad. La segunda implementación llega en la versión con hilos.'))
b.append(archivo(J + 'ids/SynchronizedFactory.java'))
b.append(archivo(J + 'ids/Ids.java'))

b.append(h3('paso-publicar', 'Paso 3. Publicar'))
b.append(F.publicar())
b.append(why('El tweet y una fila en <code>fanout_outbox</code> entran en la misma transacción. El autor ve lo suyo porque la api agrega el id a su timeline antes de contestar.',
             'Publicar en el stream desde la request: entre el commit y el <code>XADD</code> no hay transacción, como mide A09.',
             'Si Redis no responde después del commit, el cliente recibe un error y el tweet existe. Un reintento crea otro; la clave de idempotencia de A02 lo evita.'))
b.append(archivo(J + 'tweets/Tweet.java'))
b.append(archivo(J + 'tweets/NotFoundException.java'))
b.append(archivo(J + 'tweets/TweetRepository.java'))
b.append(archivo(J + 'tweets/TweetService.java'))

b.append(h3('paso-timeline', 'Paso 4. La timeline en Redis'))
b.append(F.zset())
b.append(why(f'Un sorted set con puntaje 0 y el id rellenado a 19 cifras como miembro. Con puntajes iguales Redis ordena por texto, y el puntaje es un double que no guarda exactos los enteros mayores que 2<sup>53</sup>. {DOC}',
             f'Una lista con <code>LPUSH</code>, como la de {m30("timeline-redis")}: ocupa menos, pero repetir un reparto duplica entradas.',
             'Memoria: el set ocupa más por entrada. Se recorta a 800 y vence a los 30 días sin lecturas.'))
b.append(archivo(J + 'timeline/Timelines.java'))

b.append(h3('paso-fanout', 'Paso 5. El fan-out'))
b.append(F.fanout())
b.append(why('El worker pasa la outbox a un stream, lee con un grupo de consumo, reparte por páginas y confirma al final. Una página es un script de Lua sobre varias claves.',
             'Guardar por qué página iba: es otro dato que puede quedar desfasado, y repetir todo cuesta poco porque no cambia nada.',
             'Un script con varias claves no funciona igual en Redis Cluster, donde las claves tienen que caer en el mismo slot. Aquí hay un solo Redis.'))
b.append(archivo(J + 'fanout/OutboxRelay.java'))
b.append(archivo(J + 'fanout/Fanout.java'))
b.append(archivo(J + 'fanout/FollowerPages.java'))
b.append(archivo(J + 'fanout/SequentialFanout.java'))
b.append(archivo(J + 'CrashPoints.java', 'El interruptor de la falla 1.'))
b.append(archivo(J + 'fanout/FanoutConsumer.java'))
b.append(archivo(J + 'fanout/Worker.java'))

b.append(h3('paso-leer', 'Paso 6. Leer, mezclar y reconstruir'))
b.append(F.lectura())
b.append(why(f'Leer de Redis, juntar lo de las famosas y traer el texto de todo en una consulta ({m30("hidratar")}).',
             'Una consulta por tweet (el N+1), y guardar el texto en cada timeline.',
             'Los tweets filtrados dejan la página corta: por eso <code>fromRedis</code> sigue pidiendo lotes hasta llenarla.'))
b.append(p(f'Una timeline que no existe no está vacía: hay que reconstruirla ({m30("reconstruccion")}). El orden importa.'))
b.append(F.rebuild())
b.append(archivo(J + 'timeline/TimelineService.java'))

b.append(h3('paso-follows', 'Paso 7. Seguir, dejar de seguir y borrar'))
b.append(F.borrar())
b.append(why(f'Seguir actualiza el contador y la marca de famosa en la misma transacción ({m30("hibrido-umbral")}). Borrar y dejar de seguir se resuelven al leer.',
             'Perseguir cada copia en cada timeline, y desmarcar a una famosa que baja del umbral.',
             'Lo que una cuenta publicó siendo famosa no se repartió nunca: si la marca se quitara, desaparecería.'))
b.append(archivo(J + 'follows/FollowService.java'))

b.append(h3('paso-contadores', 'Paso 8. Los contadores'))
b.append(F.contadores())
b.append(why(f'La fila en <code>likes</code> es la verdad; el número se acumula en Redis y se vuelca cada segundo como un lote con id ({m30("contadores")}). {REF}',
             'Un <code>UPDATE</code> por like, que pone todas las escrituras de un tweet viral sobre la misma fila.',
             'El número se atrasa un segundo, y si Redis pierde las sumas queda corto hasta que la conciliación recuenta. La conciliación recorre todos los tweets: sirve para el laboratorio, no para millones.'))
b.append(archivo(J + 'counters/Likes.java'))
b.append(archivo(J + 'counters/CounterFlusher.java'))
b.append(archivo(J + 'counters/CounterSchedule.java'))

b.append(h3('paso-api', 'Paso 9. La API y el primer arranque'))
b.append(archivo(J + 'web/ApiController.java'))
b.append(archivo(J + 'web/LabController.java'))
b.append(archivo(J + 'web/ApiExceptionHandler.java'))
b.append(p('Los cuatro archivos de la versión con hilos (la de la sección <a href="#hilos">La versión con hilos</a>) van en el mismo árbol; créalos antes de compilar, porque las pruebas los usan. Después, genera el wrapper de Maven, compila, levanta y carga las 101 cuentas:'))
b.append(sh('mvn -N wrapper:wrapper\n./mvnw -DskipTests package\ndocker compose up -d --build\ndocker compose ps\nbash scripts/semilla.sh'))
b.append(p('<code>docker compose ps</code> tiene que mostrar los cinco servicios como <code>healthy</code>. La semilla termina mostrando tres cuentas: <code>famosa</code> con 100 seguidores y la marca en <code>t</code>, <code>autora</code> con 40 y la marca en <code>f</code>, y la tercera sin seguidores. Los scripts usan <code>curl</code> y corren con bash (en Windows, Git Bash).'))
b.append(archivo('scripts/lib.sh'))
b.append(archivo('scripts/semilla.sql'))
b.append(archivo('scripts/semilla.sh'))
b.append(p('Un recorrido a mano: la cuenta 3 sigue a la 1 y a la 2.'))
b.append(sh("curl -s -H 'X-User: 3' http://localhost:8080/api/timeline\ncurl -s -X POST -H 'X-User: 2' -H 'Content-Type: application/json' -d '{\"body\":\"hola\"}' http://localhost:8080/api/tweets\ncurl -s -X POST -H 'X-User: 1' -H 'Content-Type: application/json' -d '{\"body\":\"a todos\"}' http://localhost:8080/api/tweets\nsleep 2\ncurl -s -H 'X-User: 3' http://localhost:8080/api/timeline\ndocker compose exec redis redis-cli ZRANGE tl:3 0 -1"))
b.append(p('La última lectura trae los dos tweets, con «a todos» primero. En <code>tl:3</code> están el centinela de ceros y un solo id, el de «hola»: el de la famosa nunca se copió.'))

b.append(h2('decisiones', 'Decisiones guiadas'))
b.append('<div data-exercise="a24-twitter"></div>\n')

# ------------------------------------------------------------------ comprobar
b.append(h2('comprueba', 'Cómo comprobar que funciona'))
b.append(h3('comprueba-pruebas', 'Las pruebas'))
b.append(p('Las pruebas levantan su propio PostgreSQL y su propio Redis con Testcontainers: necesitan Docker, no el compose. Nada corre solo; cada prueba llama al relay, al consumidor o al volcado cuando le toca.'))
b.append(F.pruebas())
b.append(archivo(T + 'TestcontainersConfig.java'))
b.append(archivo(T + 'IntegrationTest.java'))
b.append(archivo(T + 'ids/SnowflakeTest.java'))
b.append(archivo(T + 'TimelineTest.java'))
b.append(archivo(T + 'FanoutTest.java'))
b.append(archivo(T + 'counters/CounterTest.java'))
b.append(p('La quinta clase, <code>ConcurrencyTest</code>, está en <a href="#hilos">La versión con hilos</a>.'))
b.append(sh('./mvnw verify'))
b.append(p('Tienen que pasar las 20 y terminar en <code>BUILD SUCCESS</code>.'))
b.append(p('Las cuatro fallas se provocan contra el compose levantado, cada una con su script. Vuelve a correr <code>bash scripts/semilla.sh</code> si quieres partir de cero.'))

b.append(h3('comprueba-worker', 'Falla: el worker muere a mitad del fan-out'))
b.append(F.falla_worker())
b.append(archivo('scripts/worker-muere.sh'))
b.append(fail(1, 'un reparto a medias',
              '<code>bash scripts/worker-muere.sh</code>.',
              'El worker queda <code>exited</code>. El seguidor 3 muestra puntaje <code>0</code> y el 42 una línea vacía; <code>XPENDING</code> cuenta una entrada. Al volver, el 42 la tiene y los pendientes quedan en cero. Si partiste de la semilla, la timeline del 3 tiene 2 entradas, el centinela y el tweet, aunque se la escribió dos veces.',
              'Sin el <code>XACK</code> al final, la mitad de los seguidores se quedaría sin el tweet y nadie lo sabría.',
              'El script ya deja el worker levantado.'))

b.append(h3('comprueba-reloj', 'Falla: el reloj retrocede'))
b.append(F.falla_reloj())
b.append(archivo('scripts/reloj-atras.sh'))
b.append(fail(2, 'un minuto hacia atrás',
              '<code>bash scripts/reloj-atras.sh</code>. No toca el reloj de tu máquina: resta milisegundos dentro del generador.',
              'El primer <code>POST</code> da 201, el segundo 503 con los milisegundos de atraso, y el tercero 201 con un id mayor que el primero. El tweet del medio no existe en la tabla.',
              'Un id repetido pisa otro tweet o rompe la clave primaria; un 503 se reintenta.',
              'El script devuelve el reloj a cero.'))

b.append(h3('comprueba-contador', 'Falla: se pierde el contador'))
b.append(F.falla_contador())
b.append(archivo('scripts/contador-perdido.sh'))
b.append(fail(3, 'sumas borradas antes del volcado',
              '<code>bash scripts/contador-perdido.sh</code>. Detiene el worker, da 20 likes y borra <code>likes:pending</code>.',
              'Antes de borrar, Redis muestra 20. Al volver el worker se muestra 0 con 20 filas en <code>likes</code>. Después de la conciliación se muestra 20.',
              'Los contadores se pueden perder porque se pueden recalcular; las filas de likes no.',
              'No hay nada que deshacer.'))

b.append(h3('comprueba-timeline', 'Falla: la timeline vacía'))
b.append(F.falla_timeline())
b.append(archivo('scripts/timeline-vacio.sh'))
b.append(fail(4, 'Redis olvida una timeline',
              '<code>bash scripts/timeline-vacio.sh</code>.',
              '<code>EXISTS</code> da 0, el <code>GET</code> contesta 200 con tweets y la clave vuelve a tener las mismas entradas. El log de la api dice que reconstruyó la timeline 3.',
              'Devolver una lista vacía con 200 se ve como «nadie publicó nada», y no dispara ninguna alarma.',
              'No hay nada que deshacer.'))

# ------------------------------------------------------------------ hilos
b.append(h2('hilos', 'La versión con hilos'))
b.append(p('Dos lugares ganan con concurrencia explícita: el generador, donde muchas requests piden ids a la vez, y el fan-out, que espera a Redis página por página. La versión de arriba queda igual; estas clases se activan con una variable. La teoría (race conditions, deadlock, <code>Atomic*</code>, semáforos) no se desarrolla aquí: se da por conocida.'))
b.append(h3('hilos-ids', 'Snowflake sin locks'))
b.append(F.cas())
b.append(archivo(J + 'ids/AtomicSnowflake.java'))
b.append(archivo(J + 'ids/LockFreeFactory.java'))
b.append(h3('hilos-fanout', 'Páginas en paralelo'))
b.append(F.paralelo())
b.append(archivo(J + 'fanout/ParallelFanout.java', 'Un hilo virtual por página y un <code>Semaphore</code> como límite. El orden en que terminan no importa, porque cada escritura es idempotente.'))
b.append(h3('hilos-fallas', 'Las fallas de concurrencia'))
b.append(p('Ids repetidos, un contador de seguidores que pierde sumas, y un lote de likes que dos volcados toman a la vez. El último lo frena la base: los dos insertan el mismo id de lote, y el segundo espera al primero y descubre que ya está aplicado.'))
b.append(F.volcado())
b.append(archivo(T + 'ConcurrencyTest.java', 'Todos los hilos esperan en un <code>CountDownLatch</code>; el plazo de 20&#8239;s de <code>Future.get</code> convierte un bloqueo en un fallo.'))
b.append(p('Para correr el laboratorio con las dos variantes:'))
b.append(sh('SNOWFLAKE_LOCK_FREE=true FANOUT_PARALLELISM=4 docker compose up -d api worker'))
b.append(table(['', 'Tradicional', 'Con hilos'], [
    ['Generador', 'Un monitor: un hilo por vez.', 'CAS y reintento: nadie espera un lock.'],
    ['Fan-out de <i>n</i> páginas', '<i>n</i> idas a Redis, una tras otra.', 'Hasta 4 a la vez.'],
    ['Si una escritura falla', 'Se corta ahí.', 'Las demás terminan; no hay <code>XACK</code> y se repite todo.'],
    ['Qué cuesta', 'Latencia del fan-out.', 'Más conexiones ocupadas y más difícil de leer.']]))
b.append(p('Con 40 seguidores no vas a notar diferencia. La cuenta a mano, contando solo Redis y con un supuesto de 1&#8239;ms por ida: 1&#8239;000&#8239;000 de seguidores en páginas de 25 son 40&#8239;000 idas, unos 40&#8239;s en serie y unos 10&#8239;s con 4 a la vez. Por eso a esa escala las páginas se reparten además entre muchos workers.'))

b.append(repo_box('a24', 'Sube el proyecto a un repositorio propio, por ejemplo <code>a24-twitter</code>, y pega aquí el enlace.', [
    ('verify', 'Las veinte pruebas pasan con <code>./mvnw verify</code>.'),
    ('hibrido', 'Viste el tweet de la famosa en la timeline de la cuenta 3 sin que estuviera en <code>tl:3</code>.'),
    ('worker', 'Mataste al worker entre dos páginas y al volver no faltó ni sobró ninguna entrada.'),
    ('reloj', 'Atrasaste el reloj y la publicación dio 503 en lugar de un id repetido.'),
    ('contador', 'Perdiste las sumas pendientes y la conciliación devolvió los 20 likes.'),
    ('timeline', 'Borraste una timeline y la siguiente lectura la reconstruyó.'),
    ('hilos', 'Corriste el laboratorio con el generador sin locks y el fan-out en paralelo.')]))

b.append(connect([
    ('Con A00, el laboratorio', 'La misma división: la aplicación entra por PgBouncer en modo transaction y las migraciones van directo a PostgreSQL.'),
    ('Con A03, caché que aguanta un pico', 'Un tweet viral es una clave caliente también al leer. El cache-aside y el single-flight de A03 sirven para su texto.'),
    ('Con A04, primario y réplicas', 'La hidratación puede leer de una réplica, salvo justo después de publicar: es read-your-writes.'),
    ('Con A06, repartir los datos', f'Los tweets se parten por autor o por id ({m30("particion-tweets")}); la consulta de las famosas pasa a ser una por shard.'),
    ('Con A09, colas y pub/sub', 'Es la misma pareja de outbox y grupo de consumo. A09 suma la DLQ, que aquí falta: una entrada que siempre falla se reintenta para siempre.')]))

body = ''.join(b)
check_ids(body)
reales = {str(f.relative_to(SRC)).replace('\\', '/') for f in SRC.rglob('*') if f.is_file()}
assert reales == set(usados), (reales - set(usados), set(usados) - reales)
assert len(usados) == len(set(usados))

meta = {'id': 'a24', 'num': 'A24', 'file': 'a24-twitter.html', 'title': 'Mini Twitter',
        'desc': 'Timelines con ids Snowflake, fan-out a sorted sets de Redis por un stream, lectura híbrida para la cuenta famosa y likes con write-behind, en Java y Spring Boot.',
        'lead': 'Un timeline para cien cuentas y una famosa. Publicar guarda una fila y el reparto ocurre después, en un worker que puede morir a la mitad sin que sobre ni falte nada. La famosa no reparte: se mezcla al leer.',
        'block': 'Extra', 'time': '6 a 8 h', 'mods': 'M30', 'exercises': True}
out = pathlib.Path(sys.argv[1]) / 'a24.frag.html'
out.write_text('<!--META ' + json.dumps(meta, ensure_ascii=False) + '-->\n' + body, encoding='utf-8', newline='\n')
r = subprocess.run([sys.executable, str(ROOT / 'tools' / 'mkguide.py'), str(out)], cwd=ROOT)
sys.exit(r.returncode)
