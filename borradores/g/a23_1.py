# Objetivos, excusa, endpoints, dependencias, infraestructura y paso a paso.
add(objectives([
    'Repartir conexiones WebSocket entre varios pods y encontrar en cuál está cada persona con un registro de sesiones en Redis.',
    'Confirmar un mensaje solo después de guardarlo, y entregarlo en orden y al menos una vez, con un cliente que descarta repetidos.',
    'Distinguir enviado, entregado y leído, y saber qué se puede perder sin daño y qué no.',
    'Apagar un pod sin provocar una tormenta de reconexión, y medir qué hace el jitter cuando el apagado no es ordenado.',
    'Escribir en una misma conexión desde varios hilos sin corromperla, con un lock y con un hilo escritor por sesión.',
]))

# ---------------- excusa
add('<h2 id="excusa">La excusa</h2>\n')
add('<p>Un grupo de amigos quiere chatear y ver los tildes: uno cuando el servidor tiene el mensaje, dos cuando llegó al teléfono del otro y una marca de leído. Con un solo servidor es una tarde de trabajo: un mapa de usuario a conexión y listo. Deja de serlo con el segundo servidor, porque el mapa de uno no sabe nada del otro, y con el primer reinicio, porque el mapa se borra y todos vuelven a la vez.</p>\n')
add(f'<p>Es la pieza central de <a href="{M29}#conexion">M29</a>, a escala de laboratorio: <a href="{M29}#registro">gateways y registro de sesiones</a>, el <a href="{M29}#mensaje">camino de un mensaje</a> y la <a href="{M29}#tormenta">tormenta de reconexión</a>. El cifrado de extremo a extremo, los grupos, los archivos y las notificaciones push quedan fuera.</p>\n')

b = [box(20, 40, 120, 56, 'Ana', 'WebSocket', 'client', 'cli'),
     box(20, 190, 120, 56, 'Beto', 'WebSocket', 'client', 'cli'),
     box(185, 115, 110, 56, 'Gateway', 'Traefik', 'edge', 'gw'),
     box(350, 20, 170, 56, 'Pod chat-1', 'conexión de Ana', 'service', 'app'),
     box(350, 115, 170, 56, 'Pod chat-2', 'conexión de Beto', 'service', 'app'),
     box(350, 210, 170, 56, 'Pod chat-3', 'sin ellos', 'service', 'app'),
     box(600, 40, 150, 62, 'Redis', 'registro, avisos', 'cache', 'redis'),
     box(600, 185, 150, 62, 'PostgreSQL', 'buzón (PgBouncer)', 'db', 'db'),
     edge('f1', 'M140 68 L183 128', True), edge('f1', 'M140 218 L183 158', True),
     edge('f1', 'M295 130 L348 55'), edge('f1', 'M295 143 H348'), edge('f1', 'M295 156 L348 232'),
     edge('f1', 'M520 48 H598 '), edge('f1', 'M598 85 L522 135', False, 'aviso', 570, 132),
     edge('f1', 'M520 62 L598 200'), edge('f1', 'M520 160 L598 215'),
     text(20, 292, 'Los pods no se hablan entre sí: se avisan por Redis y leen los mensajes de PostgreSQL.', 'dg-small')]
add(fig(1, svg('f1', 770, 305, 'Arquitectura del chat en tres pods',
    'Ana y Beto abren un WebSocket que Traefik reparte entre tres pods. Los pods anotan en Redis en qué pod está cada persona y se avisan por Pub/Sub. Los mensajes se guardan en PostgreSQL a través de PgBouncer.',
    ''.join(b)), 'Lo que está en memoria de un pod (sus conexiones) se puede perder. Lo que no se puede perder está en PostgreSQL.', arch=True))
add(table(['#', 'De y a', 'Protocolo y formato', 'Ejemplo', 'Qué pasa si se pierde'], [
    ['1', 'Cliente y pod', 'WebSocket con JSON, por Traefik', '<code>{"type":"send","id":…,"to":"beto"}</code>', 'El cliente reintenta con el mismo <code>id</code>.'],
    ['2', 'Pod y PostgreSQL', 'SQL por PgBouncer', '<code>INSERT INTO messages</code>', 'No hay primer tilde.'],
    ['3', 'Pod y registro', 'Comandos de Redis', '<code>sess:beto = 7|chat-2</code>', 'No se avisa a nadie; el mensaje espera.'],
    ['4', 'Pod y pod', 'Redis Pub/Sub, canal <code>pod:chat-2</code>', '<code>{"kind":"wake","user":"beto"}</code>', 'Lo entrega el reenvío o la próxima conexión.'],
]))

# ---------------- endpoints
add('<h2 id="endpoints">Los endpoints</h2>\n')
add('<div class="endpoint">\n<div class="ep-head"><span class="ep-method" data-m="GET">GET</span><code class="ep-path">/ws?user={usuario}</code>' + REF + '</div>\n'
    '<p class="ep-desc">El upgrade a WebSocket. El nombre va en la URL porque es un laboratorio: no es autenticación.</p>\n'
    '<div class="ep-body"><p class="ep-sec">Códigos de respuesta</p><ul class="ep-responses">'
    '<li><span class="st st--2xx">101</span><span>Conexión aceptada; llega <code>welcome</code> con el nombre del pod.</span></li>'
    '<li><span class="st st--4xx">400</span><span>Falta <code>user</code> o no cumple <code>[a-z0-9_-]{1,32}</code>.</span></li>'
    '<li><span class="st st--5xx">503</span><span>El pod ya aceptó su cupo de este segundo. Trae <code>Retry-After</code>.</span></li>'
    '</ul></div>\n</div>\n')
add('<h3 id="frames">Los frames</h3>\n')
add(table(['Del cliente', 'Campos', 'El servidor responde'], [
    ['<code>send</code>', '<code>id</code> (UUID del cliente), <code>to</code>, <code>text</code>', '<code>sent</code> con <code>seq</code>, o <code>error</code> con <code>bad_send</code> o <code>not_saved</code>'],
    ['<code>delivered</code>', '<code>seq</code>: confirma todo hasta ahí', 'Nada al que confirma; <code>receipt</code> a cada emisor'],
    ['<code>read</code>', '<code>from</code>, <code>seq</code>', '<code>receipt</code> con <code>state: read</code> al emisor'],
    ['<code>status</code>', '<code>ids</code> de mensajes propios', '<code>receipt</code> por estado'],
    ['<code>presence</code>', '<code>user</code>', '<code>presence</code> con <code>online</code> y <code>lastSeen</code>'],
]))
add('<p>Además de las respuestas, el servidor manda <code>welcome</code>, <code>message</code> y <code>reconnect</code> (el pod se apaga). Para Kubernetes están <code>/actuator/health/liveness</code> y <code>/actuator/health/readiness</code>.</p>\n')
add(fig(2, seq('f2', 'Los tres estados de un mensaje',
    'Ana envía. El pod de Ana guarda en PostgreSQL y responde sent. Avisa por Redis al pod de Beto, que lee el buzón y entrega. Beto confirma delivered y después read; cada confirmación vuelve a Ana como receipt.',
    [('a', 'Ana'), ('p1', 'chat-1'), ('db', 'PostgreSQL'), ('p2', 'chat-2'), ('b', 'Beto')],
    [('a', 'p1', 'send', 'req'), ('p1', 'db', 'guardar', 'req'), ('p1', 'a', 'sent: ✓', 'res'),
     ('p1', 'p2', 'wake (Redis)', 'async'), ('p2', 'db', 'pendientes', 'req'), ('p2', 'b', 'message', 'req'),
     ('b', 'p2', 'delivered', 'res'), ('p2', 'a', 'receipt: ✓✓', 'res'), ('b', 'p2', 'read', 'res'),
     ('p2', 'a', 'receipt: leído', 'res')]),
    'El primer tilde depende solo de la base. Los demás dependen de que Beto esté, y pueden tardar días. Los recibos viajan por Redis hasta el pod de Ana; la figura abrevia ese salto.'))

# ---------------- dependencias
add('<h2 id="dependencias">Dependencias</h2>\n')
add(table(['Dependencia', 'Para qué'], [
    ['<code>spring-boot-starter-webmvc</code>, <code>spring-boot-starter-websocket</code>', 'El servidor embebido y el <code>WebSocketHandler</code> de Spring, sin STOMP.'],
    ['<code>spring-boot-starter-actuator</code>', 'Las sondas de liveness y readiness.'],
    ['<code>spring-boot-starter-jdbc</code>, <code>spring-boot-starter-flyway</code>, <code>flyway-database-postgresql</code>, <code>postgresql</code>', '<code>JdbcClient</code> con Hikari, transacciones y la migración al arrancar.'],
    ['<code>spring-boot-starter-data-redis</code>', 'El registro (scripts de Lua) y Pub/Sub entre pods.'],
    ['<code>spring-boot-starter-webmvc-test</code>, <code>spring-boot-testcontainers</code>, <code>testcontainers-postgresql</code>', 'JUnit, Mockito y un PostgreSQL y un Redis de verdad en las pruebas.'],
]))
add(f'<p>Versiones verificadas el 2026-12-28 en Maven Central, Docker Hub y el canal de k3s: Spring Boot 4.1.4 (el último parche de la línea 4.1) sobre Java 25, <code>postgres:18</code>, <code>redis:8.10</code>, <code>edoburu/pgbouncer:v1.26.2-p0</code>, <code>rancher/k3s:v1.36.8-k3s1</code> y <code>registry:3</code>. {DOC}</p>\n')
add(src('pom.xml', 'xml'))

# ---------------- infraestructura
add('<h2 id="infraestructura">La infraestructura</h2>\n')
add('<p>Necesitas JDK 25, Maven, Docker y, para el paso 9, <code>kubectl</code>. Crea la carpeta del proyecto con estos archivos. Primero se desarrolla con los datos en Docker Compose y la aplicación fuera; Kubernetes llega al final.</p>\n')
add(fig(3, flow('f3', 'Las dos formas de correrlo', 'Primero Compose con los datos y la aplicación en tu máquina; después todo dentro de k3s.',
    [('Compose', 'PostgreSQL, PgBouncer, Redis'), ('mvn spring-boot:run', 'dos procesos: 8080 y 8081'), ('mvn verify', 'Testcontainers'), ('k3s', 'tres pods y Traefik')], 'edge'),
    'El código es el mismo en las cuatro. Cambian las variables de entorno.'))
add(src('compose.yaml', 'yaml'))
add('<p>Redis no persiste nada a propósito: lo que guarda (en qué pod está cada uno) deja de ser cierto si todo se reinicia, y los heartbeats lo vuelven a escribir.</p>\n')
add(src('src/main/resources/application.yaml', 'yaml'))
add(src('.gitignore', 'shell'))
add(src('.gitattributes', 'shell'))

# ---------------- paso a paso
add('<h2 id="paso-a-paso">Paso a paso</h2>\n')

add('<h3 id="paso-base">Paso 1. La aplicación y sus valores</h3>\n')
add(why('Un solo servicio que es gateway y servicio de mensajes a la vez, con todos los plazos en la configuración.',
        f'Separarlos, como en <a href="{M29}#registro">M29</a>. Con tres pods, la separación agrega un salto y no enseña nada nuevo.',
        'Un plazo mal elegido respecto de otro. El TTL del registro (30 s) tiene que cubrir varios heartbeats (10 s).'))
add(fig(4, flow('f4', 'Los plazos y quién depende de quién', 'Heartbeat cada 10 segundos, TTL del registro de 30, reenvío tras 5 segundos sin escribir, apagado repartido en 10.',
    [('heartbeat', 'cada 10 s'), ('TTL sess:', '30 s: 3 heartbeats'), ('reenvío', '5 s sin escribir'), ('apagado', 'repartido en 10 s')], 'service'),
    'Cambiar uno obliga a mirar los otros.'))
add(src(J + 'ChatApplication.java', 'java'))
add(src(J + 'AppProps.java', 'java'))

add('<h3 id="paso-buzon">Paso 2. El buzón</h3>\n')
add(why('El buzón son las filas de <code>messages</code> sin <code>delivered_at</code>, con un número correlativo por destinatario que sale de una fila contador bloqueada.',
        'Una secuencia de PostgreSQL. Reparte los números antes del commit: la transacción del 41 puede confirmar después de la del 42, y un cursor que ya pasó por el 42 no vuelve por el 41.',
        'La fila contador es un punto de contención: todos los envíos a una misma persona hacen fila. Para un chat entre amigos está bien; para un grupo enorme, no.'))
add(fig(5, compare('f5', 'Secuencia contra contador bloqueado', 'Con una secuencia, el 42 puede confirmarse antes que el 41 y el lector lo salta. Con la fila contador, el segundo espera al commit del primero.',
    ['tx A toma 41 (no confirma)', 'tx B toma 42 y confirma', 'el pod entrega 42, cursor = 42', 'tx A confirma 41: queda atrás', 'un ack de 42 lo da por entregado'],
    ['tx A bloquea la fila y toma 41', 'tx B pide la fila y espera', 'tx A confirma', 'tx B toma 42 y confirma', 'los números aparecen en orden'],
    'Con secuencia', 'Con contador bloqueado'),
    'El ack es acumulativo («tengo todo hasta el 42»), así que un hueco que se llena tarde es un mensaje perdido.'))
add('<p>Es también la idempotencia: la clave primaria es <code>(sender, id)</code>, y el <code>id</code> lo genera el cliente. Un reintento encuentra la fila y devuelve el <code>seq</code> original.</p>\n')
add(src('src/main/resources/db/migration/V1__chat.sql', 'sql'))
add(src(J + 'mail/Mailbox.java', 'java'))

add('<h3 id="paso-sesion">Paso 3. El protocolo y la conexión</h3>\n')
add(why('Por cada conexión, un cursor y un lock. Todo mensaje sale leyendo el buzón desde el cursor, también el que acaba de llegar.',
        'Empujar el texto por Pub/Sub directo a la conexión. Un mensaje nuevo se adelantaría a los pendientes, y el ack del nuevo confirmaría los viejos que aún no salieron.',
        'Una consulta por aviso. Y con el lock, un cliente que lee lento hace esperar a quien quiere escribirle: es lo que arregla la <a href="#hilos">versión con hilos</a>.'))
add(fig(6, flow('f6', 'Drain: la única forma de entregar', 'Llega un aviso, se toma el lock, se leen los pendientes después del cursor en orden, se escriben y el cursor avanza.',
    [('aviso', 'wake o conexión'), ('lock', 'uno por conexión'), ('SELECT', 'seq > cursor'), ('escribir', 'cursor = seq')], 'service'),
    'Con un solo camino de salida, el orden sale de un ORDER BY.'))
add(src(J + 'protocol/ClientFrame.java', 'java'))
add(src(J + 'protocol/ServerFrames.java', 'java'))
add(src(J + 'session/ClientSession.java', 'java'))
add(src(J + 'session/LocalSessions.java', 'java'))

add('<h3 id="paso-registro">Paso 4. El registro de sesiones y la presencia</h3>\n')
add(why('<code>sess:{usuario} = "epoch|pod"</code> con TTL de 30 s. El epoch sale de un <code>INCR</code> y decide qué conexión es la nueva.',
        f'Guardar solo el nombre del pod. El cierre tardío de la conexión vieja borraría la entrada de la nueva, la carrera de <a href="{M29}#registro-detalle">M29</a>.',
        'El registro miente hasta 30 s cuando un pod muere sin limpiar. Se acepta, porque equivocarse cuesta poco: el mensaje ya está guardado.'))
add(fig(7, seq('f7', 'El epoch resuelve el cierre tardío', 'Beto se conecta a chat-1 con epoch 7, reconecta en chat-2 con epoch 8, y el borrado tardío de chat-1 con epoch 7 no borra nada.',
    [('p1', 'chat-1'), ('r', 'Redis'), ('p2', 'chat-2')],
    [('p1', 'r', 'SET 7|chat-1', 'req'), ('p2', 'r', 'SET 8|chat-2', 'req'), ('p1', 'r', 'borrar si 7|chat-1', 'fail'), ('note', 'r', 'sigue 8|chat-2')]),
    'Compare-and-delete: cada pod borra solo lo que él mismo escribió.'))
add('<p>La presencia sale de la misma clave: estás en línea si tu <code>sess:</code> existe. <code>seen:{usuario}</code> guarda la última señal. No pasa por el buzón porque perderla no importa.</p>\n')
add(src(J + 'registry/SessionRegistry.java', 'java'))

add('<h3 id="paso-router">Paso 5. Avisar al pod correcto</h3>\n')
add(why('Cada pod se suscribe a un solo canal, <code>pod:{nombre}</code>. El aviso no lleva el texto: dice «tienes correo».',
        'Que los pods se llamen por HTTP. Haría falta descubrir sus IPs y manejar timeouts, para mandar algo que se puede perder.',
        'Pub/Sub no guarda nada. Si nadie escucha, <code>PUBLISH</code> devuelve 0: la entrada era vieja y se borra.'))
add(fig(8, flow('f8', 'Cómo decide el router', 'Si la persona está en este pod se aplica directo. Si no, se lee el registro, se publica en el canal de su pod y, si nadie recibe, se borra la entrada.',
    [('¿está aquí?', 'aplicar directo'), ('GET sess:', 'sin entrada: fin'), ('PUBLISH', 'pod:chat-2'), ('¿0 oyentes?', 'borrar la entrada')], 'cache'),
    'Ningún final de este camino pierde un mensaje.'))
add(src(J + 'routing/Envelope.java', 'java'))
add(src(J + 'routing/Router.java', 'java'))
add(src(J + 'routing/PodChannel.java', 'java'))

add('<h3 id="paso-handler">Paso 6. La puerta y el protocolo</h3>\n')
add(why('El cupo de conexiones nuevas se revisa antes del upgrade, y <code>sent</code> se manda solo después del commit.',
        'Aceptar todo y encolar. Los handshakes a medio hacer consumen lo mismo que hace falta para atender a los que ya están.',
        'Un cupo demasiado bajo alarga la vuelta de todos: con 50 por segundo y por pod, 3 000 clientes tardan al menos 20 s entre tres pods.'))
add(fig(9, compare('f9', 'Cuándo confirmar', 'Confirmar antes de guardar pierde mensajes si el pod muere; confirmar después obliga al cliente a reintentar, sin pérdida.',
    ['1. responde sent', '2. el pod muere', '3. nunca se guardó', 'Ana ve un tilde y no hay mensaje'],
    ['1. guarda y hace commit', '2. el pod muere', '3. Ana no recibe sent', 'reintenta con el mismo id: una fila'],
    'Confirmar antes', 'Confirmar después'),
    f'Es store-and-forward, la decisión central de <a href="{M29}#mensaje">M29</a>.'))
add(src(J + 'ws/Admission.java', 'java'))
add(src(J + 'ws/ChatHandler.java', 'java'))
add(src(J + 'ws/WebSocketConfig.java', 'java'))

add('<h3 id="paso-reenvio">Paso 7. Heartbeat y reenvío</h3>\n')
add(why('Cada 2 s, el pod busca cuáles de sus conectados tienen pendientes; a quien lleva 5 s sin recibir nada se le vuelve a mandar todo desde el principio.',
        'Un temporizador por mensaje. Sería estado en memoria que se pierde con el pod; la base ya sabe qué falta.',
        'Repetidos: el cliente tiene que descartarlos por <code>id</code>. Un cliente que no lo hace muestra el mensaje varias veces.'))
add(fig(10, seq('f10', 'Un ack perdido', 'El pod entrega el mensaje 41, la confirmación se pierde, pasan 5 segundos sin escribir, el pod lo manda otra vez y el cliente lo descarta y confirma.',
    [('db', 'PostgreSQL'), ('p', 'chat-2'), ('b', 'Beto')],
    [('p', 'b', 'message 41', 'req'), ('b', 'p', 'delivered 41', 'fail'), ('note', 'p', '5 s sin escribir'), ('p', 'db', '¿pendientes?', 'req'), ('p', 'b', 'message 41', 'req'), ('b', 'p', 'delivered 41', 'res')]),
    'Al menos una vez en el servidor, más descarte en el cliente: una sola vez para la persona.'))
add('<p>Este trabajo no usa Redis. Aunque el registro esté caído y ningún aviso llegue, lo pendiente de cada conectado sale en unos segundos.</p>\n')
add(src(J + 'session/Background.java', 'java'))

add('<h3 id="paso-apagado">Paso 8. Apagarse sin avalancha y volver con jitter</h3>\n')
add(why('Con SIGTERM, el pod manda a cada cliente un <code>reconnect</code> con un retraso al azar dentro de 10 s y espera. El cliente, si la conexión se cae sin aviso, usa <a href="../glosario.html#t-backoff">backoff</a> exponencial con jitter completo.',
        'Dejar que Tomcat cierre todo. Todas las conexiones se cortan en el mismo instante y vuelven en el mismo instante.',
        'El plazo de Kubernetes. <code>preStop</code> (5 s) más el reparto (10 s) tienen que caber en <code>terminationGracePeriodSeconds</code> (45 s).'))
add(fig(11, flow('f11', 'El apagado, en orden', 'preStop de 5 segundos, SIGTERM, aviso de reconexión repartido en 10 segundos, espera y cierre de Tomcat.',
    [('preStop 5 s', 'sale del Service'), ('SIGTERM', 'Drainer.stop()'), ('reconnect', '0 a 10 s cada uno'), ('Tomcat para', 'ya casi vacío')], 'edge'),
    f'Es el draining de <a href="{M29}#desplegar">M29</a> con los tiempos encogidos.'))
add(src(J + 'ws/Drainer.java', 'java'))
add('<p>El teléfono es un archivo de Java que se ejecuta sin compilar ni dependencias. Guarda lo que envió sin primer tilde y lo reenvía con el mismo <code>id</code>, y descarta lo repetido.</p>\n')
add(src('scripts/Cliente.java', 'java'))
add(try_('docker compose up -d --wait\nmvn spring-boot:run                       # terminal 1: local-8080\nPORT=8081 mvn spring-boot:run             # terminal 2: local-8081\njava scripts/Cliente.java ana             # terminal 3\njava scripts/Cliente.java beto --url ws://localhost:8081/ws   # terminal 4\n# en la terminal de ana, escribe:\nbeto: hola',
    'En PowerShell, la segunda instancia es <code>$env:PORT=8081; mvn spring-boot:run</code>. Ana ve <code>✓ enviado</code> y <code>✓✓ entregado</code>; Beto ve <code>[1] ana: hola</code>. Escribe <code>/leer ana</code> en la de Beto y Ana ve <code>✓✓ leído</code>. Cada cliente dice a qué proceso está conectado: son distintos, y el mensaje cruzó por Redis.'))

add('<h3 id="paso-k3s">Paso 9. Tres pods en k3s</h3>\n')
add(why('Un k3s de un nodo dentro de un contenedor, con Traefik como <code>Gateway</code> y los datos dentro del clúster.',
        'Tres nodos y CloudNativePG, como en A07. Aquí se rompen pods, no nodos ni bases.',
        'El contenedor de k3s es <code>privileged</code>: úsalo solo en tu máquina. Todos los puertos quedan en <code>127.0.0.1</code>.'))
add(fig(12, flow('f12', 'De tu código a tres pods', 'Se compila el jar, se construye la imagen, se sube al registro local y k3s la baja para tres réplicas.',
    [('mvn package', 'chat-0.1.0.jar'), ('docker build', 'chat:1'), ('registry', 'localhost:5000'), ('Deployment', '3 réplicas')], 'edge'),
    'El nombre del pod llega por POD_NAME y es el que aparece en el registro.'))
for p, l in [('cluster/compose.yaml', 'yaml'), ('cluster/registries.yaml', 'yaml'), ('cluster/traefik-config.yaml', 'yaml'),
             ('Dockerfile', 'dockerfile'), ('k8s/namespace.yaml', 'yaml'), ('k8s/datos.yaml', 'yaml'), ('k8s/app.yaml', 'yaml'),
             ('k8s/gateway.yaml', 'yaml'), ('scripts/desplegar.sh', 'bash')]:
    add(src(p, l))
add(try_('docker compose down            # libera los puertos del paso anterior\nbash scripts/desplegar.sh\njava scripts/Cliente.java ana',
    'El último comando del script lista tres pods <code>chat-…</code> en <code>Running</code> y <code>1/1</code>. El cliente entra por <code>localhost:8080</code>, que ahora es Traefik, y dice a qué pod llegó. Los scripts son de bash: en Windows, córrelos en Git Bash.'))
