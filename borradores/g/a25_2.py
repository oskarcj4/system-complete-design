# A25, segunda parte: pasos 5 a 10.
# ---------------------------------------------------------------- 5
h3('paso-5', 'Paso 5. Un dueño por documento: lease y ruteo')
p('Cualquier réplica acepta cualquier pestaña. Cuando llega un cambio, mira en Redis quién tiene el lease del documento. Si nadie, intenta tomarlo con <code>SET NX PX</code>. Si es otro, le manda el cambio por su canal. El lease dura 10 segundos y se renueva cada 3: si la dueña muere, el documento queda sin atender a lo sumo 10 segundos.')
p('Redis Pub/Sub entrega como mucho una vez y no guarda nada ' + DOC + '. Un mensaje que nadie escucha se pierde. Lo cubren tres cosas: la pestaña reenvía si no recibe el ack, la revisión numerada deja ver un salto, y el log tiene todo lo confirmado.')
fig(seq('a25rut', 'Un cambio que entra por la réplica que no es dueña', 'La pestaña de Beto manda su cambio a app2. app2 ve en Redis que el dueño es app1 y lo publica en node:app1. app1 lo guarda en el log y publica la revisión en doc:id, que llega a las dos réplicas.',
        [('b', 'Beto'), ('a2', 'app2'), ('r', 'Redis'), ('a1', 'app1'), ('pg', 'PostgreSQL')],
        [('b', 'a2', 'op seq 1', 'req'), ('a2', 'r', 'GET lease', 'req'), ('r', 'a2', 'app1', 'res'), ('a2', 'r', 'PUBLISH node:app1', 'async'),
         ('r', 'a1', 'el cambio', 'async'), ('a1', 'pg', 'UPDATE + INSERT', 'req'), ('pg', 'a1', 'COMMIT', 'res'), ('a1', 'r', 'PUBLISH doc:id', 'async'),
         ('r', 'a2', 'rev 8', 'async'), ('a2', 'b', 'ack rev 8', 'res')]),
    '<b>Figura A25.9.</b> El ack sale después del COMMIT, pase por donde pase.')
add(f(J + 'session/OpRequest.java', 'java'))
add(f(J + 'session/Owners.java', 'java'))
add(f(J + 'session/Leases.java', 'java'))
add(f(J + 'session/Bus.java', 'java'))
add(f(J + 'session/BusConfig.java', 'java'))
add(f(J + 'session/Router.java', 'java'))
add(why('El lease solo <b>reparte</b> el trabajo; la seguridad la da la época. Renovar y soltar usan un script de Lua para no tocar un lease que ya es de otro. Los mensajes de Redis los entrega un solo hilo, así las revisiones salen en orden.',
        'Sticky sessions en un balanceador para que todas las pestañas de un documento caigan en la misma réplica. Ahorra un salto y no sobrevive a la muerte de esa réplica sin algo como esto.',
        'Cada réplica se suscribe a <code>doc:*</code> y recibe las revisiones de todos los documentos, tenga o no pestañas. Con dos réplicas no importa; con cien, sí.'))

# ---------------------------------------------------------------- 6
h3('paso-6', 'Paso 6. El dueño, con un candado por documento')
p('La dueña guarda el documento en memoria: época, revisión y texto. Para cada cambio: busca si ese envío ya está en el log, transforma el cambio contra todo lo que entró después de la revisión que la pestaña conocía, lo aplica, lo guarda y recién entonces publica.')
fig(flow('a25pro', 'Qué se hace con un cambio', 'Primero se busca el envío repetido. Después se valida la revisión base, se transforma contra lo posterior, se guarda y se publica.',
         [('¿Ya está?', '(pestaña, seq) en el log'), ('¿Base válida?', 'no futura, ni muy vieja'), ('Transformar', 'contra cada revisión posterior'), ('Aplicar', 'texto y tope de largo'),
          ('Guardar', 'con época y revisión'), ('Publicar', 'ack y op'), ('Snapshot', 'si toca')], note='Un repetido salta directo a publicar la revisión que ya existe.'),
    '<b>Figura A25.10.</b> El orden importa: publicar va después de guardar.')
add(f(J + 'session/Processor.java', 'java'))
add(f(J + 'session/LockOwners.java', 'java'))
add(why('Un <code>ReentrantLock</code> por documento: dos documentos no se esperan entre sí, y dos cambios del mismo documento van en fila. Ante una excepción la copia en memoria se descarta y se recarga del log, porque no se sabe qué quedó escrito.',
        'Un candado único para todos los documentos, que convierte al documento más lento en el freno de todos. Y publicar antes de guardar, que confirmaría cambios que se pueden perder.',
        'Una operación transformada puede quedar vacía (otro ya borró lo mismo). Se guarda igual como revisión, porque la pestaña está esperando su ack.'))

# ---------------------------------------------------------------- 7
h3('paso-7', 'Paso 7. La API y el WebSocket')
p('El manejador del WebSocket primero anota la pestaña y después lee el documento. Al revés quedaría un hueco: una revisión publicada entre la lectura y la anotación no llegaría nunca. Así puede llegar repetida, y el número de revisión la descarta. Queda un caso: una revisión que llega antes del <code>init</code> se ignora porque la pestaña todavía no tiene texto. Por eso, al recibir el <code>init</code>, pide un <code>sync</code>.')
fig(seq('a25con', 'Conectarse sin dejar un hueco', 'La réplica anota la pestaña, lee el documento y lo manda. La revisión 8, publicada en el medio, llega antes del init y la pestaña la ignora. Al recibir el init pide sync desde la 7 y la réplica le manda la 8.',
        [('t', 'Pestaña'), ('s', 'app'), ('pg', 'PostgreSQL')],
        [('t', 's', 'abre el WebSocket', 'req'), ('note', 's', '1. anota la pestaña'), ('s', 'pg', '2. snapshot + log', 'req'), ('pg', 's', 'rev 7', 'res'),
         ('s', 't', 'op rev 8 (se ignora)', 'res'), ('s', 't', 'init rev 7', 'res'), ('t', 's', 'sync rev 7', 'req'), ('s', 't', 'op rev 8 y ready', 'res')]),
    '<b>Figura A25.11.</b> Pedir lo que falta después del <code>init</code> cierra el hueco.')
add(f(J + 'web/Documents.java', 'java'))
add(f(J + 'web/DocumentController.java', 'java'))
add(f(J + 'ws/SocketHub.java', 'java'))
add(f(J + 'ws/DocSocketHandler.java', 'java'))
add(f(J + 'ws/WebSocketConfig.java', 'java'))
add(why('Dos hilos escriben en un mismo socket (el de Redis y el de la conexión), así que la sesión va envuelta en <code>ConcurrentWebSocketSessionDecorator</code>, con un tope de tiempo y de buffer: una pestaña lenta se corta en lugar de acumular memoria. Sin <code>setAllowedOrigins</code>, el navegador solo entra desde el mismo origen.',
        'Server-Sent Events para bajar y <code>POST</code> para subir. Funciona, y los cursores serían una request HTTP por cada movimiento.',
        'El <code>user</code> viene en la URL y nadie lo comprueba: sirve para pintar el nombre, no para decidir permisos.'))

# ---------------------------------------------------------------- 8
h3('paso-8', 'Paso 8. El cliente')
p(f'La pestaña no espera al servidor para mostrar lo que escribes. Tiene como mucho un cambio enviado y sin ack (<code>sent</code>) y junta lo demás en uno solo (<code>buffer</code>) con <code>compose</code>. Cuando llega un cambio ajeno, lo transforma contra esos dos antes de aplicarlo (<a href="{M31}#cliente">M31</a>).')
est = []
est.append(box(20, 40, 210, 60, 'Al día', 'sent = null', 'db'))
est.append(box(280, 40, 210, 60, 'Esperando ack', 'sent', 'service'))
est.append(box(540, 40, 210, 60, 'Esperando y juntando', 'sent + buffer', 'queue'))
est.append(edge('a25est', 'M232 56 H276', label='escribes', lx=254, ly=48))
est.append(edge('a25est', 'M278 86 H234', label='ack', lx=256, ly=100))
est.append(edge('a25est', 'M492 56 H536', label='escribes', lx=514, ly=48))
est.append(edge('a25est', 'M538 86 H494', label='ack', lx=516, ly=100))
est.append(text(385, 130, 'sin ack en 5 s: reenviar sent con el mismo seq', 'dg-small', 'middle'))
fig(svg('a25est', 770, 146, 'Los tres estados de la pestaña', 'Al día, esperando un ack, y esperando un ack mientras junta cambios nuevos. Sin ack en 5 segundos se reenvía.', '\n'.join(est)),
    '<b>Figura A25.12.</b> Un solo cambio en vuelo: el servidor nunca tiene que ordenar dos de la misma pestaña.')
add(f('src/main/resources/static/ot.js', 'js'))
add(f('src/main/resources/static/app.js', 'js'))
add(f('src/main/resources/static/index.html', 'html'))
add(f('src/main/resources/static/docs.css', 'css'))
add(why('El servidor y el navegador tienen la misma <code>transform</code>, con la misma regla de empate. El número de envío (<code>seq</code>) no cambia al reenviar: es la clave de idempotencia (<a href="../modules/m02-apis.html#idempotencia">M02</a>). Los cursores solo se mandan cuando no hay nada pendiente, porque su posición se refiere a una revisión.',
        'Bloquear el editor hasta que llegue el ack. Es simple y con 200&#8239;ms de latencia no se puede escribir.',
        'Lo pendiente vive en memoria: si recargas la página antes del ack, se pierde. El botón "Cortar la red" simula el corte sin tocar el wifi.'))

# ---------------------------------------------------------------- 9
h3('paso-9', 'Paso 9. Construir y abrir')
p('Compila, construye la imagen y levanta todo. Después abre <code>http://localhost:8080</code>: la página crea un documento y lo deja en la URL. Copia esa URL en otra ventana cambiando el puerto a <code>8081</code> y agrega <code>&amp;user=beto</code>.')
add(code('bash', './mvnw -DskipTests package\ndocker compose up -d --build --wait\ndocker compose ps'))
p('Tienen que aparecer cinco servicios como <code>healthy</code>. Lo que escribes en una ventana aparece en la otra, y debajo del editor se ve el cursor de la otra persona.')
fig(flow('a25abr', 'Las dos ventanas', 'Ana entra por el puerto 8080 y Beto por el 8081 al mismo documento.',
         [('Ana en :8080', '?doc=<id>'), ('app1', 'toma el documento'), ('app2', 'reenvía a app1'), ('Beto en :8081', '?doc=<id>&user=beto')]),
    '<b>Figura A25.13.</b> Dos réplicas distintas, un solo documento.')
add(why('Las dos ventanas entran por réplicas distintas a propósito: así cada cambio de Beto cruza el ruteo.',
        'Un Nginx delante que reparta. Es lo que harías en producción (<a href="a01-nginx.html">A01</a>) y aquí escondería qué réplica atiende a quién.',
        'Si <code>app2</code> arranca antes de que exista la imagen, Compose intentaría descargarla: <code>pull_policy: never</code> lo impide.'))

# ---------------------------------------------------------------- 10
h3('paso-10', 'Paso 10. Una pestaña desde la terminal')
p('Las fallas necesitan mandar un cambio exacto en un momento exacto, y eso no se hace con el teclado. <code>Teclear.java</code> es una pestaña mínima con el WebSocket del JDK: inserta un texto al principio, que es válido sobre cualquier estado, y espera su ack.')
fig(flow('a25tec', 'Lo que hace Teclear', 'Se conecta, lee la revisión del init, manda la operación y espera el ack con su número.',
         [('Conectar', 'puerto, doc, pestaña'), ('Leer rev', 'del init'), ('Mandar op', 'seq y base'), ('Esperar ack', '0 s: irse sin esperar')]),
    '<b>Figura A25.14.</b> El último argumento en 0 imita una red que se corta justo después de enviar.')
add(f('scripts/lib.sh', 'bash'))
add(f('scripts/Teclear.java', 'java'))
add(why('Java solo, sin compilar ni dependencias (<code>java scripts/Teclear.java</code>), y <code>curl</code> y <code>psql</code> para mirar.',
        'Automatizar un navegador. Pesa más y no deja elegir <code>base</code> y <code>seq</code>.',
        'En Windows los scripts se corren con Git Bash.'))

h2('decisiones', 'Decisiones guiadas')
p('Ocho situaciones. Responde antes de correr las fallas.')
add(predict('a25-docs'))
