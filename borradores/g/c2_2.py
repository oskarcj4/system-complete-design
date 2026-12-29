# C2, parte 2: el paso a paso.

h2('paso-a-paso', 'Paso a paso')
p('Todo el código Java va en <code>src/main/java/lab/pedidos/</code>. Los pasos siguen el orden en que viaja un '
  'pedido. El proyecto compila cuando están todos los archivos; hasta entonces es normal que el editor marque '
  'clases que faltan.')

# ---- tablas
h3('paso-tablas', '1. Las tablas y la aplicación')
p('Las reglas que no se pueden romper viven en la base: un repartidor en un solo pedido en curso, un solo pago vivo '
  'por pedido y un solo aviso por evento. El código puede tener errores; estas restricciones los convierten en una '
  'excepción en lugar de un dato mal guardado.')


def er(i):
    b = [box(20, 20, 170, 56, 'dishes', 'precio, foto', 'db'), box(20, 130, 170, 56, 'order_items', 'precio cobrado', 'db'),
         box(290, 130, 180, 56, 'orders', 'estado, version', 'db'), box(290, 20, 180, 56, 'couriers', 'order_id UNIQUE', 'db'),
         box(570, 20, 180, 56, 'payments', 'un pago vivo', 'db'), box(570, 100, 180, 56, 'provider_charges', 'simula al banco', 'external'),
         box(290, 240, 180, 56, 'outbox', 'eventos', 'queue'), box(570, 240, 180, 56, 'notifications', 'PK event_id', 'db'),
         edge(i, 'M105 130 V80'), edge(i, 'M190 158 H286'), edge(i, 'M360 130 V80'), edge(i, 'M400 76 V126'),
         edge(i, 'M570 56 L474 134'), edge(i, 'M660 76 V96', True), edge(i, 'M380 186 V236'),
         edge(i, 'M570 268 H474', True, 'event_id', 522, 260)]
    return svg(i, 770, 310, 'Las tablas y sus referencias',
               'order_items apunta a dishes y a orders. orders y couriers se apuntan entre sí. payments apunta a orders '
               'y su id es la clave del cobro en provider_charges. outbox guarda eventos de orders y notifications usa '
               'su id como clave primaria.', '\n'.join(b))


fig(er, 'Ocho tablas. Las líneas punteadas no son claves foráneas: son el mismo identificador viajando.')
add(F('src/main/resources/db/migration/V1__pedidos.sql', J + 'PedidosApplication.java', J + 'AppProps.java',
      J + 'web/ApiError.java', J + 'web/ApiExceptionHandler.java', J + 'web/SecurityConfig.java'))
why_('Las invariantes se declaran como índices únicos y <code>CHECK</code>, además de cumplirse en el código.',
     'Confiar en que todos los caminos del código comprueben antes de escribir.',
     'Un índice parcial solo vale para las filas de su <code>WHERE</code>. Si agregas un estado nuevo en curso y no lo '
     'sumas a <code>one_active_order_per_courier</code>, la barrera deja de verlo.')
p('<code>SecurityConfig</code> usa HTTP Basic sin sesión y exige una cabecera propia en todo lo que escribe, contra '
  'el <a href="../modules/m76-csrf.html">CSRF</a>: el navegador reenvía las credenciales Basic solo.')

# ---- fotos
h3('paso-fotos', '2. Fotos con URLs firmadas')
p('La api no toca los bytes: firma una URL y el navegador habla con el almacén. Es la misma idea que en '
  f'<a href="{M09}#signed-urls">M09</a> y en <a href="a11-album.html">A11</a>, reducida a un HMAC sobre método, clave '
  'y vencimiento. En producción usarías las URLs prefirmadas de S3 o R2.')
seqfig('Subir una foto con una URL firmada',
       'Rita pide una URL a la api, que firma método, clave y vencimiento. Rita sube la foto al almacén, que '
       'recalcula la firma y guarda el archivo.',
       [('r', 'Rita'), ('a', 'api'), ('f', 'files')],
       [('r', 'a', 'POST .../photo-url', 'req'), ('a', 'a', 'HMAC(PUT, clave, exp)', 'req'),
        ('a', 'r', 'uploadUrl', 'res'), ('r', 'f', 'PUT con exp y sig', 'req'),
        ('f', 'f', 'recalcula y compara', 'req'), ('f', 'r', '201', 'res')],
       'La api y el almacén comparten una clave y no se hablan entre sí.')
add(F(J + 'files/SignedUrls.java', J + 'files/FilesController.java'))
why_('Firmar método, nombre y vencimiento, y que el almacén solo crea en la firma.',
     'Pasar los bytes por la api, que ocupa un hilo y memoria por cada foto.',
     'Quien copie la URL puede usarla hasta que venza. Por eso la de subida dura 5 minutos. El tipo se comprueba '
     'con los primeros bytes: eso no garantiza una imagen válida, y un servicio real la vuelve a codificar.')

# ---- catalogo
h3('paso-catalogo', '3. El menú: búsqueda y caché')
p('La búsqueda usa <code>ILIKE</code> con un índice de trigramas. Encima va un '
  f'<a href="{M04}#patrones">cache-aside</a> en Redis con una vuelta: la clave incluye una versión del menú.')
seqfig('La versión del menú evita guardar un precio viejo',
       'La lectura toma la versión 3 y consulta la base. Mientras tanto Rita cambia el precio y sube la versión a 4. '
       'La lectura guarda el dato viejo bajo la versión 3, que ya nadie lee.',
       [('l', 'lectura'), ('r', 'Redis'), ('d', 'PostgreSQL'), ('e', 'Rita')],
       [('l', 'r', 'GET menu:version → 3', 'req'), ('l', 'd', 'SELECT (precio viejo)', 'req'),
        ('e', 'd', 'UPDATE precio', 'req'), ('e', 'r', 'INCR → 4', 'req'),
        ('l', 'r', 'SET menu:3:piz', 'req'), ('note', 'r', 'la siguiente lee menu:4:piz')],
       f'Es la carrera de <a href="{M04}#invalidacion-carrera">M04</a> resuelta sin leases: el dato viejo cae en una '
       'clave abandonada.')
add(F(J + 'catalog/Dish.java', J + 'catalog/CatalogService.java', J + 'catalog/CatalogController.java'))
why_('Clave versionada y TTL de 60 s. La caché guarda platos sin URL; la URL se firma al responder.',
     'Borrar claves al cambiar el menú (habría que saber cuáles existen) y guardar la respuesta ya firmada.',
     'Las claves de versiones viejas ocupan memoria hasta que vence su TTL. Si el <code>INCR</code> falla, el precio '
     'viejo se ve hasta 60 s; el pedido igual cobra el precio de la base.')

# ---- pedidos
h3('paso-pedidos', '4. El pedido y sus estados')
p('Un pedido avanza en una sola dirección y cada paso es un <code>UPDATE</code> con el estado de partida en el '
  '<code>WHERE</code>. La columna <code>version</code> sube con cada cambio.')
flowfig('Estados de un pedido', 'CREATED, PAID, ASSIGNED, PICKED_UP y DELIVERED, en ese orden.',
        [('CREATED', 'ana confirma'), ('PAID', 'el cobro'), ('ASSIGNED', 'el worker'), ('PICKED_UP', 'el repartidor'),
         ('DELIVERED', 'el repartidor')],
        'Cada flecha la dispara alguien distinto, y ninguna se salta un estado.')
add(F(J + 'order/Order.java', J + 'order/Outbox.java', J + 'order/OrderService.java', J + 'order/OrderController.java'))
why_('Transiciones como <code>UPDATE ... WHERE status = :from</code>; repetir la última acción devuelve 200 sin cambiar nada.',
     'Leer el estado, decidir en Java y escribir sin condición.',
     'El teléfono del repartidor reintenta cuando hay mala señal. Si repetir diera error, mostraría un fallo de algo '
     'que sí pasó.')

# ---- pago
h3('paso-pago', '5. Cobrar una sola vez')
p('Tres pasos: anotar la intención en una transacción corta, llamar al proveedor sin ninguna transacción abierta y '
  'asentar en otra. La clave de idempotencia la pone el cliente; hacia el proveedor se usa el id del pago, que es '
  f'estable entre reintentos (ver <a href="{M27}#idempotencia">M27</a>).')
seqfig('Un pago cuyo proveedor no contesta',
       'La api guarda el pago pendiente, llama al proveedor, que cobra pero no responde, y devuelve 202. El cliente '
       'reintenta con la misma clave; el proveedor devuelve el resultado anterior y el pago queda cobrado.',
       [('c', 'cliente'), ('a', 'api'), ('d', 'PostgreSQL'), ('p', 'proveedor')],
       [('c', 'a', 'pay, clave k1', 'req'), ('a', 'd', 'INSERT PENDING', 'req'),
        ('a', 'p', 'cobra(id del pago)', 'req'), ('p', 'a', 'cobró, sin respuesta', 'fail'),
        ('a', 'c', '202 PENDING', 'res'), ('c', 'a', 'pay, clave k1', 'req'),
        ('a', 'p', 'cobra(mismo id)', 'req'), ('p', 'a', 'ya cobrado', 'res'),
        ('a', 'd', 'SUCCEEDED, PAID, outbox', 'req'), ('a', 'c', '200', 'res')],
       'El cobro ocurre una vez; lo que se repite es la pregunta.')
add(F(J + 'pay/PaymentProvider.java', J + 'pay/FakeProvider.java', J + 'pay/PaymentService.java',
      J + 'pay/PaymentController.java', J + 'pay/PaymentReconciler.java'))
why_('Intención guardada antes de llamar, y <code>UPDATE ... WHERE status = \'PENDING\'</code> para asentar una sola vez.',
     'Llamar al proveedor dentro de la transacción (una conexión esperando a otra empresa) o sin guardar nada antes '
     '(un cobro del que no hay rastro).',
     'Si el proveedor nunca recibió la llamada y el cliente no vuelve, el pago queda pendiente y bloquea ese pedido. '
     'El conciliador no lo rechaza por su cuenta: no sabe si la petición sigue en camino.')
p('El proveedor es simulado: una tabla con clave primaria hace de su idempotencia. Para cobrar de verdad en modo de '
  'prueba, con firmas y webhooks, está <a href="a15-pagos.html">A15</a>.')

# ---- reparto
h3('paso-reparto', '6. El repartidor más cercano, una sola vez')
p('Redis GEO responde "quién está cerca"; PostgreSQL responde "quién está libre" y lo toma en el mismo paso. Un '
  'miembro de un conjunto GEO no vence solo, así que un segundo conjunto guarda la hora de la última señal y quien '
  'lleva más de 30 s callado se quita antes de buscar.')


def keys(i):
    b = []
    rows = [('couriers:pos', 'GEO', 'carlos → longitud, latitud'), ('couriers:seen', 'sorted set', 'carlos → hora en ms'),
            ('menu:version, menu:3:piz', 'string con TTL', 'el menú en caché'), ('ws:ticket:9f2c...', 'string, 30 s', 'id del pedido'),
            ('order.42', 'canal Pub/Sub', 'estado y posición en vivo'), ('events, grupo avisos', 'stream', 'id, order, type')]
    for n, (k, t, v) in enumerate(rows):
        y = 14 + n * 42
        b.append(f'<rect class="dg-layer" style="--c: var(--l-cache)" x="20" y="{y}" width="260" height="32" rx="6"/>')
        b.append(text(32, y + 21, k, 'dg-tiny dg-mono'))
        b.append(text(300, y + 21, t, 'dg-small'))
        b.append(f'<rect class="dg-box" x="440" y="{y}" width="310" height="32" rx="6"/>')
        b.append(text(452, y + 21, v, 'dg-tiny'))
    return svg(i, 770, 272, 'Las estructuras que viven en Redis',
               'Un conjunto GEO y un conjunto ordenado para los repartidores, cadenas para la caché y los tickets, un '
               'canal por pedido y un stream de eventos.', '\n'.join(b))


fig(keys, 'Seis usos de Redis, cada uno con la estructura que le toca.')
seqfig('Dos pedidos quieren al mismo repartidor',
       'Dos transacciones intentan el UPDATE condicional sobre carlos. La segunda espera a que la primera confirme, '
       'vuelve a evaluar la condición, cambia cero filas y prueba con diana.',
       [('a', 'pedido 1'), ('d', 'PostgreSQL'), ('b', 'pedido 2')],
       [('a', 'd', 'UPDATE carlos si libre', 'req'), ('d', 'a', '1 fila', 'res'),
        ('b', 'd', 'UPDATE carlos si libre', 'req'), ('note', 'd', 'espera al pedido 1'),
        ('a', 'd', 'COMMIT', 'req'), ('d', 'b', '0 filas', 'res'),
        ('b', 'd', 'UPDATE diana si libre', 'req'), ('d', 'b', '1 fila', 'res')],
       f'En <a href="{M05}#tx-niveles">Read Committed</a>, el <code>UPDATE</code> que esperaba vuelve a mirar la fila ya '
       'confirmada antes de tocarla.')
add(F(J + 'courier/Positions.java', J + 'courier/CourierController.java', J + 'courier/Dispatcher.java',
      J + 'courier/SequentialDispatchJob.java'))
why_('Un <code>UPDATE</code> condicional por candidato, del más cercano al más lejano, con las posiciones leídas '
     '<i>antes</i> de abrir la transacción. <code>SKIP LOCKED</code> evita que dos instancias atiendan el mismo pedido.',
     'Un lock distribuido en Redis, que habría que renovar y cercar; o <code>synchronized</code>, que solo ve un proceso.',
     'Un candidato rechazado puede quedar bloqueado hasta el commit. Como todos recorren la lista en el mismo orden no '
     'hay ciclo; si las posiciones cambian entre dos consultas, PostgreSQL podría abortar a uno y el pedido se '
     'reintenta en la ronda siguiente. "Cercano" es en línea recta, no por calles.')
p('Para buscar con PostGIS, geocercas e historial está la guía A17 (cercanía).')

# ---- seguimiento
h3('paso-seguimiento', '7. Seguimiento en vivo entre réplicas')
p('El WebSocket de Ana vive en una réplica; la posición de Carlos puede entrar por la otra. Cada cambio se publica '
  'en el canal <code>order.{id}</code> y todas las réplicas lo escuchan. Pub/Sub no guarda nada, así que al '
  'conectar se manda una foto leída de la base.')
seqfig('Una posición cruza de una réplica a otra',
       'Carlos manda su posición a api1, que la publica en Redis. api2, que tiene la conexión de Ana, la recibe y se '
       'la envía.',
       [('c', 'Carlos'), ('a', 'api1'), ('r', 'Redis'), ('b', 'api2'), ('n', 'Ana')],
       [('n', 'b', 'conecta /ws', 'req'), ('b', 'n', 'foto, version', 'res'), ('c', 'a', 'posición', 'req'),
        ('a', 'r', 'PUBLISH', 'async'), ('r', 'b', 'order.42', 'async'), ('b', 'n', 'posición', 'res')],
       f'El "registro de sesiones" de <a href="{M29}#registro">M29</a> diría en qué réplica está Ana. Con pocas '
       'réplicas, publicar a todas es más simple.')
add(F(J + 'tracking/Publisher.java', J + 'tracking/WsTickets.java', J + 'tracking/TrackingHandler.java',
      J + 'tracking/WebSocketConfig.java'))
why_('Pub/Sub para lo efímero, una foto al conectar y un número de versión para descartar lo atrasado.',
     'Sesiones pegajosas en Nginx, o que cada réplica consulte la base por cada conexión.',
     'Un aviso publicado mientras el navegador está desconectado se pierde. La foto lo compensa para el estado; las '
     'posiciones intermedias no se recuperan, y no hace falta.')

# ---- avisos
h3('paso-avisos', '8. Avisos por cola')
p(f'El evento se guarda junto con el cambio (<a href="{M07}#outbox">outbox</a>). El worker lo pasa a un stream, lo '
  'lee con un grupo de consumo y escribe el aviso en la bandeja del cliente.')
flowfig('De la transacción al aviso',
        'La transacción guarda pedido y outbox; el relay publica en el stream; el consumidor inserta el aviso; el '
        'cliente lo lee.',
        [('transacción', 'pedido y outbox'), ('relay', 'XADD, marca'), ('consumidor', 'INSERT, XACK'), ('bandeja', 'GET /notifications')],
        'Cada flecha puede repetirse; ninguna puede saltarse.', 'queue')
add(F(J + 'notify/OutboxRelay.java', J + 'notify/NotificationConsumer.java', J + 'notify/NotificationController.java'))
why_('Al menos una vez, con el efecto protegido por <code>event_id</code> como clave primaria.',
     f'"Exactamente una vez" prometido por la cola (<a href="{M07}#semanticas">M07</a>) y publicar después del commit sin outbox.',
     'El aviso aquí es una fila, así que efecto y marca son lo mismo. Si fuera un SMS, entre enviarlo y anotarlo cabe '
     'una caída: habría que mandar el id del evento como clave de idempotencia al proveedor.')
p('El consumidor borra cada entrada después de confirmarla: el stream no crece. Con dos grupos leyendo el mismo '
  'stream no podrías borrar así. Reintentos, DLQ y Kafka están en <a href="a09-colas.html">A09</a> y en la guía A18.')

# ---- navegador
h3('paso-navegador', '9. La página')
p('Lo mínimo para verlo: buscar, elegir, pagar y mirar el recorrido. Todo se escribe con <code>textContent</code>, '
  'y la reconexión espera un tiempo creciente con azar: hasta 0.5, 1, 2, 4, 8 y 10 s.')
flowfig('Reconexión del navegador', 'Al cerrarse el WebSocket, espera, pide un ticket nuevo, conecta y recibe la foto.',
        [('se cierra', 'onclose'), ('espera', 'al azar, creciente'), ('ticket nuevo', 'POST'), ('foto', 'estado y versión')],
        f'Sin el azar, todos los teléfonos volverían a la vez (<a href="{M29}#tormenta">M29</a>).', 'client')
add(F('src/main/resources/static/index.html', 'src/main/resources/static/app.js'))
why_('Un ticket de un solo uso en la URL del WebSocket, y el <code>Origin</code> comprobado en el servidor.',
     'Poner la contraseña en la URL, que termina en los logs de acceso.',
     'El ticket también aparece en los logs, pero ya está gastado. Abre la página en <code>localhost</code>: con '
     '<code>127.0.0.1</code> el <code>Origin</code> no coincide y el WebSocket se rechaza.')

# ---- scripts
h3('paso-scripts', '10. Los scripts y el arranque')
p('Los scripts usan la api como lo haría cada persona. <code>lib.sh</code> tiene lo común; los cuatro '
  '<code>falla*.sh</code> se usan en la sección de comprobación.')
flowfig('Orden de arranque', 'Compilar el jar, crear .env, levantar compose y abrir el navegador.',
        [('mvn verify', 'jar y pruebas'), ('.env', 'dos secretos'), ('compose up', 'seis procesos, dos datos'), ('localhost:8080', 'ana')],
        'La imagen copia el jar: cada cambio de código pide compilar y reconstruir.')
add(F('scripts/lib.sh', 'scripts/limpiar.sh', 'scripts/subir-foto.sh'))
run('mvn -q -DskipTests package\ncp .env.example .env        # y cambia los dos valores\n'
    'docker compose up -d --build --wait\ndocker compose ps')
p('Sin <code>.env</code>, Compose avisa que las variables no están y la aplicación se niega a arrancar. '
  'Todos los servicios tienen que aparecer como <code>healthy</code>. Abre <code>http://localhost:8080</code> y entra '
  'como <code>ana</code> con la contraseña de <code>.env</code>. Para una foto, con cualquier JPEG tuyo de menos de '
  '2 MiB: <code>scripts/subir-foto.sh 1 pizza.jpg</code> tiene que imprimir <code>201</code> y, con el vencimiento '
  'alargado, <code>403</code>.')
