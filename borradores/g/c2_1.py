# C2, parte 1: objetivos, la excusa, endpoints, dependencias e infraestructura.

add(objectives([
    'Cobrar un pedido una sola vez aunque el proveedor no conteste y el cliente insista.',
    'Asignar el repartidor libre más cercano sin dárselo a dos pedidos.',
    'Mostrar el recorrido en vivo con WebSocket y Pub/Sub entre dos réplicas, y sobrevivir a que una muera.',
    'Avisar por una cola sin perder eventos ni repetir avisos, aunque el worker esté detenido.',
    'Servir el menú desde una caché que no se queda con precios viejos, y las fotos con URLs firmadas.',
]))

h2('excusa', 'La excusa')
p('Un local de comida del barrio quiere recibir pedidos sin pagarle a una plataforma. Ana busca "pizza", paga, y '
  'quiere ver por dónde viene. Rita cambia precios y sube fotos. Carlos y Diana reparten: su teléfono manda la '
  'posición cada pocos segundos. Suena a cuatro pantallas, y las dificultades no están en las pantallas: están en '
  'lo que pasa cuando dos cosas ocurren a la vez o algo se cae a la mitad.')


def arch(i):
    b = [box(20, 20, 150, 56, 'Navegador', 'cliente, reparto', 'client'),
         box(230, 20, 130, 56, 'Nginx', ':8080', 'edge'),
         box(430, 10, 130, 44, 'api1', None, 'service'),
         box(430, 66, 130, 44, 'api2', None, 'service'),
         box(620, 20, 130, 56, 'files', ':9000', 'service'),
         box(230, 170, 150, 60, 'PostgreSQL', 'la verdad', 'db'),
         box(430, 170, 150, 60, 'Redis', 'caché, GEO, colas', 'cache'),
         box(620, 170, 130, 60, 'worker', 'reparte y avisa', 'service'),
         edge(i, 'M170 48 H226', False, 'HTTP, WS', 199, 40),
         edge(i, 'M360 40 L426 32'), edge(i, 'M360 56 L426 86'),
         edge(i, 'M470 112 L350 166'), edge(i, 'M510 112 V166'),
         edge(i, 'M685 230 V250 H305 V234'), edge(i, 'M620 212 H584'),
         edge(i, 'M95 78 V130 H685 V80', True, 'foto con URL firmada', 210, 124)]
    return svg(i, 770, 262, 'Arquitectura del sistema de pedidos',
               'El navegador entra por Nginx, que reparte entre dos réplicas de la api. Las réplicas y el worker usan '
               'PostgreSQL y Redis. Las fotos se suben y bajan directo del proceso files con una URL firmada.',
               '\n'.join(b))


fig(arch, 'Una imagen, tres papeles (api, worker, files). PostgreSQL decide; Redis ayuda.')
add(table(['#', 'De → a', 'Qué viaja', 'Si falla'], [
    ['1', 'navegador → api', 'HTTP con Basic; WebSocket con un ticket', 'se reconecta a la otra réplica'],
    ['2', 'api → PostgreSQL', 'pedidos, pagos, outbox', 'la petición falla y no deja nada a medias'],
    ['3', 'api → Redis', 'caché del menú, posiciones, publicaciones', 'menú desde la base; sin seguimiento en vivo'],
    ['4', 'worker → Redis y PostgreSQL', 'eventos, candidatos, asignaciones', 'los pedidos esperan, no se pierden'],
    ['5', 'navegador → files', 'los bytes de una foto, con URL firmada', 'menú sin foto'],
]))
p('El mapa completo de un sistema de mensajería en tiempo real está en '
  f'<a href="{M29}#mapa">M29</a>; aquí lo armas en chico.')

h2('endpoints', 'Los endpoints')
p('Cinco cuentas de laboratorio: <code>ana</code> y <code>beto</code> compran, <code>rita</code> es el restaurante, '
  '<code>carlos</code> y <code>diana</code> reparten. Todo <code>POST</code>, <code>PATCH</code> o <code>PUT</code> a '
  'la api lleva además la cabecera <code>X-Requested-With</code>.')


def ep(method, path, desc, codes):
    lis = ''.join(f'<li><span class="st st--{c[0]}xx">{c}</span><span>{t}</span></li>' for c, t in codes)
    add(f'<div class="endpoint">\n<div class="ep-head"><span class="ep-method" data-m="{method}">{method}</span>'
        f'<code class="ep-path">{path}</code></div>\n<p class="ep-desc">{desc}</p>\n'
        f'<div class="ep-body"><ul class="ep-responses">{lis}</ul></div>\n</div>\n')


ep('GET', '/dishes?q=', 'El menú, filtrado por parte del nombre, con una URL firmada por foto.',
   [('200', 'lista de platos'), ('400', 'búsqueda de más de 50 caracteres')])
ep('PATCH', '/dishes/admin/{id}', 'Rita cambia precio o disponibilidad.',
   [('200', 'cambiado'), ('403', 'no es el restaurante'), ('404', 'no existe el plato')])
ep('POST', '/dishes/admin/{id}/photo-url', 'Devuelve una URL para subir la foto.',
   [('200', 'uploadUrl, vale 5 minutos')])
ep('PUT', 'http://localhost:9000/files/{key}', 'Sube la foto. La firma va en la URL; no hay contraseña.',
   [('201', 'guardada'), ('400', 'no es un JPEG'), ('403', 'firma mala o vencida'), ('413', 'más de 2 MiB')])
ep('POST', '/orders', 'Crea un pedido. El precio lo pone el servidor.',
   [('201', 'en CREATED'), ('400', 'cantidades fuera de rango'), ('409', 'un plato ya no está')])
ep('POST', '/orders/{id}/pay', 'Cobra. Lleva <code>Idempotency-Key</code> y un token: <code>tok_ok</code>, '
   '<code>tok_declined</code> o <code>tok_timeout</code>.',
   [('200', 'cobrado'), ('202', 'sin respuesta del proveedor: pendiente'), ('402', 'rechazado'),
    ('409', 'ya pagado o con otro pago en curso'), ('422', 'la clave se usó con otros datos')])
ep('POST', '/orders/{id}/ws-ticket', 'Un pase de 30 s y un solo uso para el WebSocket.',
   [('200', 'ticket'), ('404', 'no es tu pedido')])
ep('GET', '/ws?ticket=', 'El seguimiento: una foto del estado y después cada cambio y cada posición.',
   [('101', 'conectado'), ('401', 'ticket usado o vencido')])
ep('POST', '/couriers/me/location', 'La posición del repartidor. Hay además <code>/couriers/me/available</code> y '
   '<code>GET /couriers/me/order</code>.', [('204', 'guardada'), ('400', 'coordenadas fuera de rango')])
ep('POST', '/couriers/me/orders/{id}/pickup', 'Recogido; <code>/deliver</code> lo entrega y libera al repartidor.',
   [('200', 'nuevo estado, también si se repite'), ('403', 'el pedido no es tuyo'), ('409', 'estado que no toca')])
ep('GET', '/notifications', 'La bandeja de avisos del cliente.', [('200', 'los últimos 50')])

h2('dependencias', 'Dependencias')
p('Java 25 y Spring Boot 4.1.1, como <a href="a28-cine.html">A28</a>. No hay librería de pagos, ni de almacén de '
  'objetos, ni de colas aparte de Redis.')
add(table(['Dependencia', 'Para qué'], [
    ['<code>webmvc</code>', 'la API REST y los archivos estáticos'],
    ['<code>websocket</code>', 'el seguimiento en vivo'],
    ['<code>security</code>', 'HTTP Basic, roles y cabeceras'],
    ['<code>jdbc</code>, <code>postgresql</code>', 'SQL a mano con <code>JdbcClient</code>: se ve cada bloqueo'],
    ['<code>flyway</code>', 'las tablas, con versión'],
    ['<code>data-redis</code>', 'caché, GEO, Pub/Sub y Streams'],
    ['<code>testcontainers</code> (test)', 'un PostgreSQL y un Redis de verdad en las pruebas'],
]))
add(F('pom.xml'))

h2('infraestructura', 'La infraestructura')
p('Crea una carpeta <code>c2-pedidos</code>. Necesitas un JDK 25, Maven (o el wrapper), Docker con Compose y un '
  'shell con <code>bash</code> y <code>curl</code> (en Windows, Git Bash). Los puertos quedan atados a '
  '<code>127.0.0.1</code>: nada se ve desde tu red.')
add(table(['Servicio', 'Imagen', 'Puerto en tu máquina', 'Guarda'], [
    ['postgres', '<code>postgres:18</code>', '5437', 'todo lo que importa'],
    ['redis', '<code>redis:8.10</code>', '6387', 'caché, posiciones, eventos en tránsito'],
    ['api1, api2, worker', 'tu jar', 'ninguno', 'nada: se pueden matar'],
    ['files', 'tu jar', '9000', 'las fotos, en un volumen'],
    ['nginx', '<code>nginx:1.30</code>', '8080', 'nada'],
]))
add(F('compose.yaml', 'nginx/default.conf', 'Dockerfile', '.env.example', '.gitignore', '.gitattributes',
      'src/main/resources/application.yaml'))
cmpfig('Qué se guarda dónde', 'PostgreSQL guarda lo que no se puede perder; Redis, lo que se puede reconstruir.',
       ['pedidos, pagos y repartidor asignado', 'eventos sin publicar (outbox)', 'avisos entregados',
        'si se pierde, se perdió el negocio'],
       ['menú en caché (se vuelve a leer)', 'posiciones (llegan otra vez en segundos)', 'tickets (se piden de nuevo)',
        'eventos ya publicados y sin consumir (AOF)'],
       'PostgreSQL', 'Redis',
       'La excepción está abajo a la derecha: un evento ya marcado como publicado depende de que Redis no lo pierda.')
p('Con <code>appendfsync everysec</code>, una caída brusca de Redis puede llevarse cerca del último segundo de '
  'eventos, que la outbox ya da por publicados. Aquí eso cuesta un aviso; el reparto no se entera, porque busca '
  'los pedidos en <code>PAID</code> en la tabla y no en la cola.')
