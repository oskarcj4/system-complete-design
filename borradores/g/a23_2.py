# Decisiones, comprobación, hilos, repositorio y conectar.
add('<h2 id="decisiones">Decisiones guiadas</h2>\n')
add('<p>Ocho decisiones sobre el chat que acabas de construir. Respóndelas antes de romperlo.</p>\n')
add('<div data-exercise="a23-chat"></div>\n')

add('<h2 id="comprueba">Cómo comprobar que funciona</h2>\n')
add('<h3 id="comprueba-pruebas">Las pruebas</h3>\n')
add('<p>Levantan la aplicación entera con un PostgreSQL y un Redis en contenedores, y le hablan por WebSocket como lo haría un teléfono. El heartbeat y el reenvío no corren solos: cada prueba los llama cuando le toca, para no depender del reloj.</p>\n')
add(fig(13, flow('f13', 'Qué cubre cada clase', 'DeliveryTest cubre el camino feliz, FailureTest las fallas y ConcurrencyTest las carreras.',
    [('DeliveryTest', '4: estados, buzón, id'), ('FailureTest', '4: ack, registro, epoch'), ('ConcurrencyTest', '3: seq, id, escritura')], 'service'),
    'Once pruebas. Se corren con mvn verify y necesitan Docker.'))
for n in ['TestcontainersConfig', 'TestClient', 'IntegrationTest', 'DeliveryTest', 'FailureTest', 'ConcurrencyTest']:
    add(src(T + n + '.java', 'java'))
add(try_('mvn verify', 'Tienen que correr 11 pruebas sin fallas. No hay Gatling en esta guía: la carga que interesa son conexiones abiertas que se caen juntas, y la genera <code>Tormenta.java</code> en la falla 4.'))

add('<h3 id="comprueba-fallas">Las cuatro fallas</h3>\n')
add('<p>Se provocan en el clúster del paso 9. Cada script se detiene y te pide que actúes en otra terminal. Todos cargan el mismo archivo:</p>\n')
add(fig(14, flow('f14', 'Qué rompe cada script', 'Pod muerto, registro con un pod inexistente, ack que nunca llega y reinicio con cientos de conexiones.',
    [('falla-pod', 'muere con sesiones'), ('falla-registro', 'pod fantasma'), ('falla-ack', 'sin confirmar'), ('falla-tormenta', 'vuelven todos')], 'edge'),
    'Antes de cada una, escribe qué esperas ver.'))
add(src('scripts/lib.sh', 'bash'))

add('<h3 id="comprueba-pod">Falla: el pod muere con sus sesiones</h3>\n')
add(fig(15, seq('f15', 'Muerte de un pod', 'chat-2 muere; Beto reconecta en chat-3 con un epoch mayor y recibe lo pendiente desde el buzón.',
    [('b', 'Beto'), ('p2', 'chat-2'), ('r', 'Redis'), ('p3', 'chat-3'), ('db', 'PostgreSQL')],
    [('cut', 'chat-2 muere sin limpiar'), ('b', 'p3', 'reconecta', 'req'), ('p3', 'r', 'SET epoch mayor', 'req'), ('p3', 'db', 'pendientes', 'req'), ('p3', 'b', 'message', 'res')]),
    'Lo que se pierde con el pod es la conexión y el cursor, y los dos se reconstruyen.'))
add(src('scripts/falla-pod.sh', 'bash'))
add(fail(1, 'un pod muere sin avisar', 'Con <code>java scripts/Cliente.java beto</code> abierto, corre <code>bash scripts/falla-pod.sh</code>.',
    'El cliente de Beto pierde la conexión, espera un tiempo al azar y entra a otro pod. El registro muestra el pod nuevo con un epoch mayor; si miras antes de que reconecte, todavía muestra el muerto, con hasta 30 s de TTL. Lo que le envíes llega.',
    'Es lo normal en producción: nodos que se apagan, procesos sin memoria. Nadie ejecuta código de limpieza.', '',
    before='abre también a Ana en otra terminal para mandarle algo.'))

add('<h3 id="comprueba-registro">Falla: el registro miente</h3>\n')
add(fig(16, flow('f16', 'Una entrada vieja se cura sola', 'Ana escribe a Carla, el pod publica en un canal sin oyentes, borra la entrada y el mensaje espera en el buzón.',
    [('sess:carla', '0|chat-fantasma'), ('PUBLISH', 'devuelve 0'), ('borrar', 'si sigue igual'), ('buzón', 'espera a Carla')], 'cache'),
    'El primer envío que la usa la elimina.'))
add(src('scripts/falla-registro.sh', 'bash'))
add(fail(2, 'una entrada apunta a un pod que no existe', 'Con Ana conectada y Carla no, corre <code>bash scripts/falla-registro.sh</code>.',
    'Ana recibe <code>✓ enviado</code> igual. Un pod registra <code>entrada vieja de carla borrada: chat-fantasma no escucha</code>, la clave desaparece y la fila sigue con <code>delivered_at</code> vacío. Al conectar a Carla, el mensaje llega.',
    'El registro siempre sabe algo que dejó de ser cierto. El diseño no lo evita: hace que no cueste un mensaje.', ''))

add('<h3 id="comprueba-ack">Falla: la confirmación se pierde</h3>\n')
add(fig(17, compare('f17', 'Qué ve cada lado sin ack', 'El servidor ve el mensaje pendiente y lo reenvía; el cliente lo recibe repetido y lo descarta.',
    ['la fila sigue sin delivered_at', 'cada 5 a 7 s se manda otra vez', 'Ana se queda en un tilde'],
    ['muestra el mensaje una vez', 'después: «duplicado descartado»', 'al confirmar: dos tildes'],
    'En el servidor', 'En el teléfono'),
    'Repetir es la forma barata de no perder.'))
add(src('scripts/falla-ack.sh', 'bash'))
add(fail(3, 'el destinatario nunca confirma', 'Abre <code>java scripts/Cliente.java dani --sin-ack</code> y corre <code>bash scripts/falla-ack.sh</code>.',
    'Dani ve el mensaje y, cada 5 a 7 segundos, <code>duplicado descartado</code>. La primera consulta muestra <code>delivered_at</code> vacío. Al reabrir sin <code>--sin-ack</code>, lo recibe, confirma, la columna se llena y Ana ve el segundo tilde.',
    'Un ack se pierde cada vez que un teléfono entra en un túnel justo después de recibir.', ''))

add('<h3 id="comprueba-tormenta">Falla: la tormenta de reconexión</h3>\n')
add('<p><code>Tormenta.java</code> abre N conexiones y vuelve a abrirlas cuando se caen. Imprime una línea por segundo.</p>\n')
add(src('scripts/Tormenta.java', 'java'))
add(src('scripts/falla-tormenta.sh', 'bash'))
add('<p>La cuenta, antes de correrla (con los pods ya listos; mientras arrancan, los intentos fallan y el tope crece, así que los tiempos son un mínimo). Cada pod admite 50 conexiones nuevas por segundo con una ráfaga de 50, así que tres pods admiten 150. Con 900 clientes repartidos parejo (un supuesto: Traefik no lo garantiza):</p>\n')
add(table(['Situación', 'Intentos que llegan', 'Contra 150 por segundo'], [
    ['Despliegue ordenado: cada pod reparte sus ~300 en 10 s', '~30 por segundo, un pod a la vez', 'Sobra cupo.'],
    ['Borrado forzado, sin jitter', 'Los 900 en el mismo instante, y otra vez 2, 4, 8, 16 y 30 s después', 'Entran como mucho ~150 por oleada: 6 oleadas, en los segundos 1, 3, 7, 15, 31 y 61.'],
    ['Borrado forzado, con jitter', 'Cada cliente elige un momento al azar entre 0 y el tope, que se duplica', 'La primera oleada (tope de 1 s) también supera el cupo; las siguientes quedan cada vez más repartidas.'],
]))
add(fig(18, compare('f18', 'La forma de la carga', 'Sin jitter los intentos llegan en oleadas; con jitter llegan repartidos.',
    ['un pico de intentos', 'segundos en cero', 'otro pico, menor', 'más segundos en cero'],
    ['intentos repartidos', 'en todos los segundos', 'menos rechazos por segundo', 'sin oleadas'],
    '--sin-jitter (esperado)', 'con jitter (esperado)'),
    'Es el dibujo cualitativo. Los números de tu corrida salen de la columna intentos.'))
add(fail(4, 'reiniciar con cientos de conexiones', 'En una terminal, <code>java scripts/Tormenta.java 900</code>; en otra, <code>bash scripts/falla-tormenta.sh</code>. Repite con <code>--sin-jitter</code>.',
    'En el despliegue, <code>abiertas</code> baja poco y vuelve, porque los pods se vacían de a uno. En el borrado forzado cae a 0. Sin jitter, <code>intentos</code> aparece en picos separados por segundos en cero y <code>rechazos</code> sube en cada pico; con jitter, se reparte. Anota cuántos segundos tarda cada corrida en volver a 900.',
    f'La causa se arregla (los pods vuelven) y el daño sigue por los reintentos sincronizados: <a href="{M29}#tormenta">la falla metaestable de M29</a>.', ''))
add('<div class="table-wrap">\n<table class="t">\n<thead><tr><th>Corrida</th><th>Segundos hasta 900</th><th>Pico de intentos</th><th>Rechazos totales</th></tr></thead>\n<tbody><tr><td>Despliegue</td><td></td><td></td><td></td></tr><tr><td>Forzado con jitter</td><td></td><td></td><td></td></tr><tr><td>Forzado sin jitter</td><td></td><td></td><td></td></tr></tbody>\n</table>\n</div>\n')

# ---------------- hilos
add('<h2 id="hilos">La versión con hilos</h2>\n')
add('<p>A una misma conexión le escriben a la vez el hilo que atiende sus frames, el que escucha Redis y el del reenvío. <code>WebSocketSession.sendMessage</code> no admite dos llamadas simultáneas: con Tomcat, la segunda puede fallar con <code>IllegalStateException</code>. El paso 3 lo resuelve con un lock por conexión. Funciona, y tiene un costo: si Beto lee lento, el <code>send</code> se queda escribiendo con el lock tomado, y todo el que quiera escribirle espera, incluido el hilo de Ana que acaba de mandar el mensaje y el que escucha Redis para <b>todo el pod</b>.</p>\n')
add(fig(19, compare('f19', 'Lock contra un escritor por sesión', 'Con lock, los hilos hacen fila detrás de una escritura lenta. Con cola y un escritor, dejan la tarea y siguen.',
    ['hilo de Redis: espera el lock', 'hilo de Ana: espera el lock', 'reenvío: espera el lock', 'escritura lenta: tiene el lock'],
    ['hilo de Redis: encola y sigue', 'hilo de Ana: encola y sigue', 'reenvío: encola y sigue', 'escritor de Beto: es el único que espera'],
    'Con lock (paso 3)', 'Con un hilo escritor'),
    'Un cliente lento solo debe poder frenarse a sí mismo.'))
add('<p>La versión con hilos da a cada conexión una cola acotada y un hilo virtual que la consume. Es el único que toca el socket y el cursor, así que no hace falta lock. Cambian dos archivos; el resto del proyecto queda igual.</p>\n')
add(src('src/main/java/lab/chat/session/ClientSession.java', 'java', 'hilos/session/ClientSession.java'))
add(src('src/main/java/lab/chat/session/LocalSessions.java', 'java', 'hilos/session/LocalSessions.java'))
add('<p>Tres detalles que importan:</p>\n<ul>\n<li><b>La cola es acotada</b> (1 000). Sin tope, un cliente que no lee acumula tareas hasta agotar la memoria del pod. Al llenarse se cierra su conexión, y no se pierde nada: sigue en el buzón.</li>\n<li><b><code>drainQueued</code></b> junta los avisos. Mil mensajes para Beto no son mil consultas en fila.</li>\n<li><b>El hilo se detiene</b> cuando la conexión sale del mapa. Sin eso, cada reconexión dejaría un hilo bloqueado en <code>take()</code> para siempre.</li>\n</ul>\n')
add('<h3 id="hilos-pruebas">Provocar las fallas de concurrencia</h3>\n')
add(f'<p><code>ConcurrencyTest</code> (arriba) vale para las dos versiones: suelta 40 hilos con un <code>CountDownLatch</code> sobre una conexión falsa que detecta escrituras superpuestas, y 50 emisores sobre el mismo buzón. Quita el lock de <code>send</code> y de <code>drain</code> en la versión tradicional y corre la tercera prueba: la carrera puede aparecer como escrituras superpuestas o mensajes repetidos. La prueba siguiente solo pasa con hilos; agrégala como <code>{T}SlowClientTest.java</code>.</p>\n')
add(fig(20, seq('f20', 'La prueba del cliente lento', 'La escritura no termina nunca; 1500 llamadas a send vuelven igual y, al llenarse la cola, la conexión se cierra.',
    [('t', 'La prueba'), ('s', 'ClientSession'), ('k', 'socket falso')],
    [('t', 's', 'send x 1500', 'req'), ('s', 'k', 'sendMessage (colgado)', 'req'), ('note', 's', 'cola llena en 1000'), ('s', 'k', 'close', 'fail')]),
    'Con un timeout de 5 s: si send bloquea, la prueba falla en lugar de colgarse.'))
add(src(T + 'SlowClientTest.java', 'java', 'hilos/SlowClientTest.java'))
add(try_('mvn verify', 'Con los dos archivos cambiados y la prueba nueva, son 12 pruebas sin fallas. Para llevar esta versión al clúster, corre <code>bash scripts/desplegar.sh</code> y después <code>kubectl -n chat rollout restart deploy/chat</code>: el manifiesto no cambió, así que sin el reinicio los pods siguen con la imagen anterior.'))
add(table(['', 'Lock por conexión', 'Hilo escritor por conexión'], [
    ['Quién espera a un cliente lento', 'Todo el que le escribe', 'Solo su hilo'],
    ['Orden de salida', 'El del que gana el lock', 'El de la cola'],
    ['Errores de envío', 'Se ven en quien llama', 'Solo en el log: quien encola no se entera'],
    ['Memoria por conexión', 'Un lock', 'Un hilo virtual y una cola de hasta 1 000 tareas'],
    ['Cuándo alcanza', 'Pocos usuarios, clientes en una red buena', 'Cuando hay clientes lentos'],
]))
add('<p>Spring trae <code>ConcurrentWebSocketSessionDecorator</code>, que pone un buffer y un límite de tiempo de envío delante de la conexión. Aquí se escribe a mano para ver dónde está la cola y qué pasa cuando se llena.</p>\n')
add(callout('tradeoff', 'Lo que este laboratorio no hace', '<p>No autentica (el nombre va en la URL), admite una conexión por persona y no por dispositivo, no borra los mensajes entregados (M29 sí), no pide control de flujo por ventanas al descargar el buzón, y tiene una sola réplica de PostgreSQL y de Redis. El texto viaja sin cifrado de extremo a extremo ni TLS.</p>'))

# ---------------- repositorio y conectar
add(repo_box('a23', 'Sube el proyecto a un repositorio propio, por ejemplo <code>a23-whatsapp</code>, y pega aquí el enlace.', [
    ('verify', 'Las once pruebas pasan con <code>mvn verify</code>.'),
    ('local', 'Con dos procesos locales, un mensaje cruzó de uno a otro y viste los tres estados.'),
    ('k3s', 'Desplegaste tres pods en k3s y chateaste a través de Traefik.'),
    ('pod', 'Mataste el pod de Beto y el mensaje llegó igual.'),
    ('registro', 'Viste borrarse una entrada de un pod que no existe.'),
    ('ack', 'Sin ack viste los reenvíos y el descarte; con ack, el segundo tilde.'),
    ('tormenta', 'Comparaste las tres corridas de la tormenta y llenaste la tabla.'),
    ('hilos', 'Las doce pruebas pasan con la versión con hilos.'),
]))
add(connect([
    ('Con <a href="a07-kubernetes.html">A07, Kubernetes</a>', 'El clúster es el mismo k3s con más nodos. Lleva los tres pods a nodos distintos y apaga un nodo entero: es la falla 1 con un tercio de las conexiones.'),
    ('Con <a href="a09-colas.html">A09, colas</a>', 'Para una notificación push, quien no está conectado necesita un trabajo en una cola: la outbox de A09 lo publica en el mismo commit que el mensaje. El cliente que descarta repetidos es el consumidor idempotente de allí.'),
    ('Con <a href="a12-sesiones.html">A12, sesiones</a>', 'Reemplaza <code>?user=</code> por la cookie de sesión: el interceptor de admisión lee quién es antes del upgrade y comprueba el <code>Origin</code>.'),
    ('Con <a href="a14-observabilidad.html">A14, observabilidad</a>', 'Las cuatro señales que faltan: conexiones abiertas por pod, handshakes por segundo, rechazos por admisión y la edad del mensaje pendiente más viejo.'),
]))
