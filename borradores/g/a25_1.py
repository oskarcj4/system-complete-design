# A25, primera parte: objetivos, excusa, endpoints, dependencias, infraestructura y pasos 1 a 4.
add(objectives([
    'Escribir <code>transform</code> de OT para texto plano y probar TP1 con miles de casos al azar.',
    'Dar a cada documento un solo dueño con un lease, y hacer que la base rechace al dueño viejo.',
    'Guardar el documento como un log de operaciones, con snapshots que se pueden perder sin perder texto.',
    'Construir un cliente que escribe sin esperar, reenvía sin duplicar y se pone al día al reconectar.',
    'Comparar un candado por documento con un actor por documento.',
]))

h2('excusa', 'La excusa')
p(f'Ana y Beto abren el mismo texto. Los dos escriben en la misma línea, a la vez. La forma obvia es guardar el texto entero con un <code>PUT</code> cada vez que alguien deja de escribir. El último gana y lo del otro desaparece sin aviso. Guardar solo los cambios ("inserta X en la posición 2") tampoco alcanza: la posición 2 de Beto ya no es la misma si Ana insertó algo antes. La salida que estudiaste en <a href="{M31}#ot">M31</a> es la transformación de operaciones (OT): un servidor pone todos los cambios en fila y ajusta las posiciones de cada uno según lo que entró antes.')
p('Para que la fila exista, alguien tiene que mandar en ella. Aquí cada documento tiene un <b>dueño</b>: una de las dos réplicas de la app. El resto del proyecto trata de qué pasa cuando ese dueño falla a medias.')

arch = []
arch.append(box(20, 30, 130, 56, 'Pestaña de Ana', 'ot.js + app.js', 'client', 'tab'))
arch.append(box(20, 214, 130, 56, 'Pestaña de Beto', 'ot.js + app.js', 'client', 'tab2'))
arch.append(box(230, 30, 140, 56, 'app1', ':8080, dueña', 'service', 'app1'))
arch.append(box(230, 214, 140, 56, 'app2', ':8081', 'service', 'app2'))
arch.append(box(450, 122, 130, 56, 'Redis', 'lease, pub/sub', 'cache', 'redis'))
arch.append(box(620, 30, 130, 56, 'PostgreSQL', 'log y época', 'db', 'pg'))
arch.append(box(620, 214, 130, 56, 'Snapshots', 'disco o R2', 'db', 'snap'))
arch.append(edge('a25arch', 'M152 58 H226', label='WebSocket', lx=189, ly=50))
arch.append(edge('a25arch', 'M152 242 H226', label='WebSocket', lx=189, ly=234))
arch.append(edge('a25arch', 'M300 88 L446 138', label='lease, doc:{id}', lx=385, ly=100))
arch.append(edge('a25arch', 'M300 212 L446 162', label='node:{id}', lx=385, ly=207))
arch.append(edge('a25arch', 'M372 48 H616', label='SQL por PgBouncer', lx=494, ly=40))
arch.append(edge('a25arch', 'M372 70 H600 V242 H616', dashed=True, label='cada 5 revisiones', lx=594, ly=206, anchor='end'))
fig(svg('a25arch', 770, 290, 'Las piezas del editor',
        'Dos pestañas se conectan por WebSocket, cada una a una réplica. app1 tiene el lease del documento en Redis y es la única que escribe: transforma, guarda en el log de PostgreSQL y publica la revisión en el canal del documento. app2 le reenvía los cambios de su pestaña por el canal del nodo dueño. Los snapshots van a una carpeta o a R2.',
        '\n'.join(arch)),
    '<b>Figura A25.1.</b> Una sola réplica escribe cada documento. La otra recibe a sus pestañas y le pasa los cambios.', True)

add(table(['De y a', 'Protocolo y formato', 'Ejemplo'], [
    ['Pestaña a réplica', 'WebSocket, JSON', '<code>{"type":"op","seq":3,"base":7,"op":[2,"X"]}</code>'],
    ['Réplica a dueña', 'Redis Pub/Sub, canal <code>node:app1</code>', 'El mismo cambio con el documento y la pestaña'],
    ['Dueña a PostgreSQL', 'SQL en una transacción', 'Sube <code>head_rev</code> solo si la época es la suya, e inserta la revisión'],
    ['Dueña a todas', 'Redis Pub/Sub, canal <code>doc:{id}</code>', '<code>{"type":"op","rev":8,"op":[2,"X"],"client":"…"}</code>'],
    ['Réplica a pestaña', 'WebSocket, JSON', '<code>ack</code> a quien escribió y <code>op</code> a los demás'],
]))
p(f'No hay autenticación: cualquiera que llegue a <code>127.0.0.1:8080</code> puede editar. El proyecto trata de concurrencia; el inicio de sesión ya lo construiste, o lo puedes construir, en <a href="a12-sesiones.html">A12</a> y <a href="a13-oauth.html">A13</a>.')

h2('endpoints', 'Los endpoints')
endpoint('POST', '/api/docs', REF, 'Crea un documento vacío. Lo llama la página cuando abres la raíz sin <code>?doc</code>.', [
    ('Request', 'http', 'POST /api/docs HTTP/1.1\nContent-Type: application/json\n\n{"title": "Notas"}'),
    ('Respuesta 201', 'json', '{"id": "<uuid>"}'),
])
endpoint('GET', '/api/docs/{id}', REF, 'El texto actual, armado con el último snapshot que sirva más el log, y quién es el dueño. <code>GET /api/docs</code> lista los últimos 50 con su época y su revisión.', [
    ('Respuesta 200', 'json', '{"id": "<uuid>", "rev": 8, "text": "hola", "owner": "app1"}'),
])
endpoint('GET', '/api/docs/{id}/revisions?after=5', REF, 'Las revisiones posteriores a la 5, en orden. Es el historial del documento.', [
    ('Respuesta 200', 'json', '[{"type": "op", "rev": 6, "op": [2, "X"], "client": "…", "seq": 1, "user": "ana"}]'),
])
endpoint('GET', '/ws/docs/{id}?client=…&user=…&since=5', REF, 'Sube a WebSocket (<a href="../modules/m02-apis.html#websocket-cable">M02</a>). Sin <code>since</code>, el primer mensaje es el documento entero; con <code>since</code>, llegan solo las revisiones que faltan y un <code>ready</code>.', [
    ('La pestaña manda', 'json', '{"type": "op", "seq": 3, "base": 7, "op": [2, "X"]}\n{"type": "cursor", "pos": 4, "rev": 7}\n{"type": "sync", "rev": 7}'),
    ('El servidor manda', 'json', '{"type": "init", "rev": 7, "doc": "abcd"}\n{"type": "ready", "rev": 7}\n{"type": "ack", "rev": 8, "seq": 3}\n{"type": "op", "rev": 8, "op": [2, "X"], "client": "…", "seq": 3, "user": "ana"}\n{"type": "cursor", "client": "…", "user": "beto", "pos": 4, "rev": 7}\n{"type": "leave", "client": "…"}\n{"type": "resync", "to": "…", "reason": "…"}\n{"type": "error", "to": "…", "reason": "…"}'),
])

h2('dependencias', 'Dependencias')
p('Java 25 y Spring Boot. Las versiones son las de las guías anteriores de la serie; el 28 de diciembre de 2026 se comprobó que Spring Boot 4.1.1 y AWS SDK 2.55.14 existen en Maven Central (ya hay más nuevas: 4.2.1 y 2.61.8) y que las cuatro imágenes existen en Docker Hub. ' + DOC)
add(table(['Dependencia', 'Para qué'], [
    ['<code>spring-boot-starter-webmvc</code> y <code>-websocket</code>', 'La API HTTP y el WebSocket'],
    ['<code>spring-boot-starter-jdbc</code>, <code>postgresql</code>', 'SQL a mano con <code>JdbcClient</code>: la condición de la escritura se ve'],
    ['<code>spring-boot-starter-flyway</code>, <code>flyway-database-postgresql</code>', 'Crear las tablas'],
    ['<code>spring-boot-starter-data-redis</code>', 'Lease y Pub/Sub'],
    ['<code>spring-boot-starter-actuator</code>', 'El <code>health</code> que mira Compose'],
    ['<code>software.amazon.awssdk:s3</code>', 'Hablar con R2, que tiene la API de S3'],
    ['<code>testcontainers-postgresql</code> y las de test', 'Probar contra un PostgreSQL y un Redis de verdad'],
]))
add(f('pom.xml', 'xml'))
p('Con Maven instalado, genera una vez el wrapper en la carpeta del proyecto y usa <code>./mvnw</code> desde ahí.')
add(code('bash', 'mvn wrapper:wrapper'))

h2('infra', 'La infraestructura')
p('Cinco contenedores: PostgreSQL, PgBouncer en modo transacción, Redis y dos réplicas de la app, que escuchan solo en <code>127.0.0.1</code>. Flyway va directo a PostgreSQL porque toma un bloqueo de sesión que el modo transacción no conserva. Los snapshots van a un volumen que comparten las dos réplicas: si cada una tuviera el suyo, la nueva dueña no vería las fotos de la anterior.')
fig(flow('a25inf', 'El orden de arranque', 'Primero PostgreSQL y Redis quedan sanos, después PgBouncer, y al final las dos réplicas. app2 usa la imagen que construye app1.',
         [('postgres, redis', 'healthcheck propio'), ('pgbouncer', 'espera a postgres'), ('app1', 'construye la imagen'), ('app2', 'misma imagen')]),
    '<b>Figura A25.2.</b> Cada servicio espera a que el anterior responda, no solo a que arranque.')
add(f('compose.yaml', 'yaml'))
add(f('Dockerfile', 'dockerfile'))
add(f('.env.example', 'bash'))
add(f('.gitignore', 'text'))
add(f('.gitattributes', 'text'))
p('El <code>.gitattributes</code> obliga a guardar los <code>.sh</code> con fin de línea LF: con CRLF, Bash falla. La imagen corre con el usuario por defecto, que es root; el manifiesto de k3s del final la corre sin privilegios.')

h2('paso-a-paso', 'Paso a paso')

# ---------------------------------------------------------------- 1
h3('paso-1', 'Paso 1. Las tablas')
p('El documento <b>es</b> el log de operaciones. La tabla <code>documents</code> no guarda el texto: guarda el número de la última revisión y la época del dueño actual. El texto se reconstruye aplicando las operaciones en orden.')
tab = []
tab.append(box(20, 30, 220, 76, 'documents', 'epoch = 2, head_rev = 3', 'db'))
tab.append(box(285, 30, 220, 76, 'revisions', 'PK (doc_id, rev)', 'db'))
tab.append(box(550, 30, 200, 76, 'snapshots', 'rev, object_key, sha256', 'db'))
tab.append(edge('a25tab', 'M283 68 H244', label=None))
tab.append(edge('a25tab', 'M548 68 H509', label=None))
for i, (rev, op, ep) in enumerate([(1, '["hola"]', 1), (2, '[4," mundo"]', 1), (3, '["¡"]', 2)]):
    tab.append(text(285, 140 + 20 * i, f'rev {rev}   {op}   época {ep}', 'dg-small dg-mono'))
tab.append(text(20, 140, 'Texto en rev 3:', 'dg-small'))
tab.append(text(20, 162, '¡hola mundo', 'dg-label dg-mono'))
fig(svg('a25tab', 770, 200, 'Tres tablas', 'documents tiene la época y la última revisión. revisions tiene una operación por revisión, con la época de quien la escribió. snapshots apunta a fotos del texto en una revisión dada.', '\n'.join(tab)),
    '<b>Figura A25.3.</b> Aplicar las tres revisiones en orden sobre un texto vacío da el documento.')
add(f('src/main/resources/db/migration/V1__docs.sql', 'sql'))
add(f('src/main/resources/application.yaml', 'yaml'))
add(f(J + 'DocsApplication.java', 'java'))
add(f(J + 'DocsProps.java', 'java'))
add(why('Un log de operaciones con una clave primaria <code>(doc_id, rev)</code> y un índice único <code>(doc_id, client_id, seq)</code>. La primera impide dos revisiones con el mismo número; el segundo, guardar dos veces el mismo envío.',
        'Guardar el texto entero en una columna y pisarlo. Es más simple y pierde el historial, el autor de cada cambio y la posibilidad de transformar un cambio atrasado.',
        'El log crece sin fin. Aquí nunca se compacta; en <a href="../modules/m31-google-docs.html#persistencia">M31</a> está la cuenta de cuánto ocupa a escala.'))

# ---------------------------------------------------------------- 2
h3('paso-2', 'Paso 2. La operación y transform')
p(f'Una operación recorre el texto de izquierda a derecha con tres componentes: un número positivo <b>conserva</b> caracteres, un texto <b>inserta</b> y un número negativo <b>borra</b>. <code>[2, "X", -1]</code> sobre <code>abcd</code> conserva <code>ab</code>, inserta <code>X</code>, borra <code>c</code> y deja <code>d</code>, que queda implícita.')
opf = []
for i, (lab, sub, lay) in enumerate([('2', 'conserva "ab"', 'service'), ('"X"', 'inserta', 'edge'), ('-1', 'borra "c"', 'queue'), ('(fin)', 'conserva "d"', 'client')]):
    opf.append(box(20 + i * 188, 20, 166, 58, lab, sub, lay))
opf.append(text(385, 112, 'abcd  →  abXd', 'dg-label dg-mono', 'middle'))
fig(svg('a25op', 770, 130, 'Una operación', 'La operación 2, X, menos 1 convierte abcd en abXd.', '\n'.join(opf)),
    '<b>Figura A25.4.</b> El formato es el de la biblioteca ot.js. ' + DOC)
p(f'<code>transform(a, b)</code> recibe dos operaciones escritas sobre el mismo texto y devuelve <code>a′</code> y <code>b′</code>. La condición se llama TP1 (<a href="{M31}#ot">M31</a>): aplicar <code>a</code> y después <code>b′</code> da lo mismo que aplicar <code>b</code> y después <code>a′</code>.')
dia = []
dia.append(box(315, 14, 140, 44, 'abcd', None, 'client'))
dia.append(box(130, 112, 140, 44, 'abXcd', None, 'service'))
dia.append(box(500, 112, 140, 44, 'abYcd', None, 'edge'))
dia.append(box(315, 210, 140, 44, 'abYXcd', None, 'db'))
dia.append(edge('a25tp', 'M330 60 L222 108', label='a = [2,"X"]', lx=236, ly=76))
dia.append(edge('a25tp', 'M440 60 L548 108', label='b = [2,"Y"] (ya en el log)', lx=586, ly=76))
dia.append(edge('a25tp', 'M222 158 L330 206', label="b' = [2,\"Y\"]", lx=232, ly=196))
dia.append(edge('a25tp', 'M548 158 L440 206', label="a' = [3,\"X\"]", lx=540, ly=196))
fig(svg('a25tp', 770, 270, 'El diamante de TP1 con dos inserciones en la misma posición',
        'Desde abcd, a inserta X y b inserta Y en la posición 2. b ya está en el log, así que Y queda primero. Por los dos caminos se llega a abYXcd.', '\n'.join(dia)),
    '<b>Figura A25.5.</b> El empate se decide a favor de lo que ya está en el log, y los dos caminos terminan igual.')
p('El otro caso que hay que mirar a mano son dos borrados que se solapan. Sobre <code>abcdef</code>, <code>a = [1, -3]</code> borra <code>bcd</code> y <code>b = [2, -3]</code> borra <code>cde</code>. Lo que borran las dos (<code>cd</code>) no se vuelve a borrar: <code>a′ = [1, -1]</code> quita solo la <code>b</code>, <code>b′ = [1, -1]</code> quita solo la <code>e</code>, y los dos caminos dan <code>af</code>.')
sol = []
for i, ch in enumerate('abcdef'):
    sol.append(box(245 + i * 48, 40, 42, 40, ch, None, 'service'))
sol.append('<path class="dg-frame" d="M293 28 H431"/>' + text(362, 20, 'a borra bcd', 'dg-small', 'middle'))
sol.append('<path class="dg-frame" d="M341 92 H479"/>' + text(410, 110, 'b borra cde', 'dg-small', 'middle'))
sol.append(text(385, 140, 'las dos: cd (una sola vez)   solo a: b   solo b: e   queda: af', 'dg-small', 'middle'))
fig(svg('a25del', 770, 156, 'Borrados que se solapan', 'a borra bcd y b borra cde sobre abcdef. El resultado es af.', '\n'.join(sol)),
    '<b>Figura A25.6.</b> Borrar dos veces lo mismo se llevaría texto de más.')
add(f(J + 'ot/TextOp.java', 'java'))
add(f(J + 'ot/Transform.java', 'java'))
add(f(J + 'ot/OpJson.java', 'java'))
add(why('OT con un servidor que ordena, solo para texto plano. Las posiciones son unidades UTF-16, igual que en JavaScript, y <code>apply</code> rechaza un corte entre las dos mitades de un emoji.',
        f'Un CRDT (<a href="{M31}#crdt">M31</a>), que no necesita servidor que ordene y a cambio guarda un identificador por carácter. Y TP2, que hace falta cuando no hay un orden central.',
        'Un caso mal resuelto no lanza una excepción: deja dos pestañas con textos distintos. Por eso la prueba de TP1 genera miles de pares al azar en lugar de unos pocos casos escritos a mano.'))

# ---------------------------------------------------------------- 3
h3('paso-3', 'Paso 3. El log, con época')
p(f'Tomar un documento es sumar uno a su época. Escribir exige presentar esa época y la revisión sobre la que se calculó. Las dos condiciones van dentro del <code>UPDATE</code>: si no coinciden, toca cero filas y no se inserta nada. Es el <i>fencing</i> de <a href="../modules/m061-teoria-distribuida-a-fondo.html#leases">M06.1</a>.')
fig(seq('a25fen', 'Un dueño viejo contra la época', 'app1 toma el documento con época 1 y se congela antes de escribir. app2 lo toma con época 2 y escribe la revisión 2. app1 despierta e intenta escribir con época 1: cero filas.',
        [('a1', 'app1'), ('pg', 'PostgreSQL'), ('a2', 'app2')],
        [('a1', 'pg', 'claim: época 1, head 1', 'req'), ('note', 'a1', 'se congela antes de escribir'),
         ('a2', 'pg', 'claim: época 2, head 1', 'req'), ('a2', 'pg', 'UPDATE … epoch=2, head=1', 'req'), ('pg', 'a2', '1 fila: rev 2', 'res'),
         ('a1', 'pg', 'UPDATE … epoch=1, head=1', 'req'), ('pg', 'a1', '0 filas: no escribe', 'fail')]),
    '<b>Figura A25.7.</b> El proceso congelado no sabe que perdió el documento. La base sí.')
add(f(J + 'log/Revision.java', 'java'))
add(f(J + 'log/RevisionLog.java', 'java'))
add(why('La época vive en la misma fila que protege, en PostgreSQL. <code>claim</code> va <b>antes</b> de leer el documento: si fuera después, otro podría escribir entre la lectura y la toma, y esta copia nacería atrasada.',
        'Un contador en Redis. Redis puede volver de un reinicio sin sus datos, y un contador que retrocede deja entrar al dueño viejo.',
        'La pausa de <code>labPause</code> es solo del laboratorio, y por defecto vale cero. Está ahí para congelar a un dueño justo entre decidir y escribir.'))

# ---------------------------------------------------------------- 4
h3('paso-4', 'Paso 4. Los snapshots')
p('Abrir un documento aplicando un millón de operaciones es lento. Cada 5 revisiones se guarda el texto entero como un objeto, con su SHA-256 en la base. Para abrir se usa el más nuevo que pase el hash, y se aplica encima el log que falta. Cinco es un número de laboratorio para verlo pronto; M31 usa 500.')
snp = []
snp.append(box(20, 30, 150, 58, 'snapshot 5', 'hash bien', 'db'))
snp.append(box(20, 112, 150, 58, 'snapshot 10', 'corrupto', None, cls='dg-bad'))
for i in range(7):
    snp.append(box(210 + i * 77, 30, 66, 58, f'rev {i + 6}', None, 'queue'))
snp.append(edge('a25snp', 'M172 59 H206'))
snp.append(text(385, 130, 'texto = snapshot 5 + revisiones 6 a 12', 'dg-label'))
snp.append(text(385, 154, 'se saltó el 10: su hash no coincide', 'dg-small dg-fail-text'))
fig(svg('a25snp', 770, 184, 'Abrir un documento con el último snapshot roto', 'El snapshot 10 no pasa el hash, así que se usa el 5 y se aplican las revisiones 6 a 12.', '\n'.join(snp)),
    '<b>Figura A25.8.</b> Un snapshot es un atajo. Si falta o está roto, se tarda más y el resultado es el mismo.')
add(f(J + 'snapshot/SnapshotStore.java', 'java'))
add(f(J + 'snapshot/DirSnapshotStore.java', 'java'))
add(f(J + 'snapshot/R2SnapshotStore.java', 'java'))
add(f(J + 'snapshot/SnapshotConfig.java', 'java'))
add(f(J + 'snapshot/History.java', 'java'))
add(why('El objeto se guarda primero y la fila después: una fila nunca apunta a algo que no se llegó a escribir. Si falla, se anota en el registro y la edición sigue.',
        'Guardar el snapshot dentro de la transacción de la revisión. Ataría cada edición a la velocidad del almacén de objetos.',
        'En la versión con candado el snapshot se escribe con el documento bloqueado, así que un almacén lento frena a quien escribe. La versión con hilos lo manda a otro hilo.'))
