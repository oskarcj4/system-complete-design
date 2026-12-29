# C2, parte 3: decisiones, comprobación, hilos, repositorio y cómo conectar.

h2('decisiones', 'Decisiones guiadas')
p('Ocho decisiones del sistema. Respóndelas antes de provocar las fallas.')
add('<div data-exercise="c2-pedidos"></div>\n')

h2('comprueba', 'Cómo comprobar que funciona')
h3('comprueba-pruebas', 'Las pruebas')
p('Las pruebas levantan un PostgreSQL y un Redis desechables; necesitas Docker encendido y nada más. Nada corre '
  'solo: cada prueba llama al reparto, al relay o al consumidor cuando quiere.')
add(F(T + 'TestcontainersConfig.java', T + 'IntegrationTest.java', T + 'CatalogTest.java', T + 'PaymentTest.java',
      T + 'DispatchTest.java', T + 'NotificationTest.java', T + 'TrackingTest.java', T + 'files/SignedUrlsTest.java'))
p('Falta <code>ConcurrencyTest</code>, que está en <a href="#hilos">la versión con hilos</a>. Cuando lo agregues, '
  '<code>mvn verify</code> tiene que terminar en verde con 23 pruebas.')
run('mvn verify')


def falla(n, sid, title, make, script, cmd, pasa, importa):
    h3(sid, f'Falla {n}: {title}')
    make()
    add(F(script))
    run(cmd)
    add(callout('fail', 'Qué tiene que pasar', f'<p>{pasa}</p>\n<p><b>Por qué importa.</b> {importa}</p>'))


falla(1, 'comprueba-repartidor', 'dos pedidos y un repartidor',
      lambda: cmpfig('Un repartidor para dos pedidos', 'Antes de la entrega, un pedido asignado y otro pagado; después, el segundo asignado.',
                     ['pedido 1: ASSIGNED a carlos', 'pedido 2: PAID, sin repartidor', 'nadie recibe un error'],
                     ['pedido 1: DELIVERED', 'pedido 2: ASSIGNED a carlos', 'lo tomó la ronda siguiente'],
                     'Antes de entregar', 'Después de entregar', 'El segundo pedido espera en la tabla, no en la memoria de nadie.'),
      'scripts/falla1-un-repartidor.sh', 'scripts/falla1-un-repartidor.sh',
      'La primera tabla muestra un pedido <code>ASSIGNED</code> con <code>carlos</code> y el otro <code>PAID</code> con '
      '<code>-</code>. La segunda, el primero <code>DELIVERED</code> y el que esperaba <code>ASSIGNED</code>.',
      'Con dos pedidos en la moto de una sola persona, uno llega tarde y nadie se entera hasta que el cliente llama.')

falla(2, 'comprueba-pago', 'el pago repetido',
      lambda: flowfig('Cinco intentos sobre un pedido', 'Timeout, dos reintentos, un intento con otros datos y otro con clave nueva.',
                      [('1: 202', 'sin respuesta'), ('2: 200', 'misma clave'), ('3: 200', 'mismo pago'), ('4: 422', 'otro token'), ('5: 409', 'ya pagado')],
                      'Cinco peticiones, un cobro.'),
      'scripts/falla2-pago-repetido.sh', 'scripts/falla2-pago-repetido.sh',
      'Los códigos salen en ese orden: 202, 200, 200, 422 y 409. Los tres primeros repiten el mismo '
      '<code>paymentId</code> y el conteo final de cobros es <code>1</code>. Si el conciliador pasa entre el paso 1 y '
      'el 2 (a los 15 s), el paso 2 responde 200 igual.',
      'El doble cobro es el error que el cliente no perdona, y aparece justo cuando la red anda mal.')

falla(3, 'comprueba-pod', 'la réplica que muere',
      lambda: seqfig('El navegador pasa a la otra réplica', 'Muere la réplica con la conexión; el navegador pide otro ticket y recibe la foto de la otra.',
                     [('n', 'navegador'), ('x', 'nginx'), ('a', 'api1'), ('b', 'api2')],
                     [('n', 'a', 'WebSocket abierto', 'req'), ('cut', 'docker compose kill api1'), ('n', 'x', 'onclose, ticket nuevo', 'req'),
                      ('x', 'b', 'nuevo /ws', 'req'), ('b', 'n', 'foto: estado y versión', 'res'), ('b', 'n', 'posiciones', 'res')],
                     'Se pierde la conexión, no el pedido.'),
      'scripts/falla3-pod-caido.sh', 'scripts/limpiar.sh\n# pide desde la página y mira qué réplica dice; después:\n'
      'scripts/falla3-pod-caido.sh api1     # o api2, la que muestre la página\ndocker compose start api1',
      'La página muestra "Reconectando...", después el estado "por" la otra réplica y la latitud vuelve a cambiar. Los '
      'cuatro <code>GET</code> del script imprimen <code>200</code>; alguno puede tardar unos 2 s mientras Nginx '
      'descubre que la réplica no está. Anota cuánto tardó en tu máquina.',
      'En <a href="a07-kubernetes.html">Kubernetes</a> los pods se reemplazan en cada despliegue. Un sistema que solo '
      'funciona si nadie se reinicia no se puede actualizar.')

falla(4, 'comprueba-cola', 'la cola detenida',
      lambda: cmpfig('Con y sin worker', 'Sin worker los pedidos se aceptan y los eventos esperan; al volver se procesan una vez.',
                     ['el pago responde 200', 'el pedido queda en PAID', 'un evento sin publicar en outbox'],
                     ['el pedido pasa a ASSIGNED', 'dos avisos: pago y asignación', 'republicar no agrega avisos'],
                     'Worker detenido', 'Worker de vuelta', 'La cola separa aceptar un pedido de todo lo que viene después.'),
      'scripts/falla4-cola-detenida.sh', 'scripts/falla4-cola-detenida.sh',
      'Con el worker detenido: <code>200</code>, el pedido en <code>PAID</code> y <code>1</code> evento pendiente. Con '
      'el worker de vuelta: <code>ASSIGNED</code> a <code>carlos</code> y <code>2</code> avisos. Al publicar los '
      'eventos otra vez, siguen siendo <code>2</code>.',
      'Las colas se detienen en cada despliegue del consumidor. Lo que importa es que al volver no falte ni sobre nada.')

# ---- hilos
h2('hilos', 'La versión con hilos')
p('El reparto del paso 6 atiende un pedido por vez. Con muchos esperando, cada uno paga dos consultas a Redis y una '
  'transacción antes de que empiece el siguiente. La versión con hilos lanza un hilo virtual por pedido y un '
  '<code>Semaphore</code> deja pasar de a cuatro, menos que las 10 conexiones del pool. La teoría (hilos virtuales, '
  'pools, deadlock) está en <a href="ah-hilos.html">la guía AH</a>.')


def timeline(i):
    b = [text(20, 24, 'Secuencial: 8 pedidos, uno tras otro', 'dg-group')]
    for k in range(8):
        x = 20 + k * 90
        b.append(f'<rect class="dg-layer" style="--c: var(--l-service)" x="{x}" y="36" width="86" height="28" rx="5"/>')
        b.append(text(x + 43, 55, f'p{k + 1}', 'dg-tiny', 'middle'))
    b.append(text(20, 96, 'Paralelo: 4 permisos, dos tandas', 'dg-group'))
    for k in range(8):
        x = 20 + (k // 4) * 90
        y = 108 + (k % 4) * 32
        b.append(f'<rect class="dg-layer" style="--c: var(--l-queue)" x="{x}" y="{y}" width="86" height="28" rx="5"/>')
        b.append(text(x + 43, y + 19, f'p{k + 1}', 'dg-tiny', 'middle'))
    b.append(text(220, 170, 'Si cada pedido tarda t: 8t contra 2t, en el mejor caso.', 'dg-small'))
    return svg(i, 770, 244, 'Reparto secuencial y paralelo',
               'Ocho pedidos en fila ocupan ocho unidades de tiempo; con cuatro permisos ocupan dos.', '\n'.join(b))


fig(timeline, 'La cuenta supone que la base no es el cuello de botella. Si todos quieren al mismo repartidor, esperan entre sí.')
add(F(J + 'courier/ParallelDispatchJob.java'))
run('DISPATCH_PARALLEL=true docker compose up -d worker')
p('La clase que decide quién gana (<code>Dispatcher</code>) no cambia. Ese es el punto: la corrección ya estaba en la '
  'base, y por eso se puede paralelizar sin agregar un solo lock en Java. También vale con dos instancias del worker.')
h3('hilos-fallas', 'Las fallas de concurrencia, con JUnit')
cmpfig('Leer y escribir contra UPDATE condicional', 'La versión ingenua da el repartidor a dos pedidos; la condicional, a uno.',
       ['1. A lee: libre', '2. B lee: libre', '3. A escribe', '4. B escribe encima'],
       ['1. A: UPDATE si libre, 1 fila', '2. B: UPDATE si libre, espera', '3. A confirma', '4. B: 0 filas, otro candidato'],
       'Ingenua', 'Condicional', 'Entre leer y escribir cabe otra persona; dentro de un UPDATE, no.')
seqfig('Un deadlock entre dos transacciones', 'Una toma a carlos y pide a diana; la otra al revés. PostgreSQL aborta a una.',
       [('a', 'tx A'), ('d', 'PostgreSQL'), ('b', 'tx B')],
       [('a', 'd', 'bloquea carlos', 'req'), ('b', 'd', 'bloquea diana', 'req'), ('a', 'd', 'pide diana', 'req'),
        ('b', 'd', 'pide carlos', 'req'), ('d', 'b', 'deadlock detected', 'fail'), ('d', 'a', 'sigue', 'res')],
       'Nadie más tiene dos repartidores a la vez en este sistema; la prueba muestra por qué.')
add(F(T + 'ConcurrencyTest.java'))
add(table(['Prueba', 'Qué pone a la vez', 'Qué afirma'], [
    ['ingenua', '2 lecturas, con barrera', 'las dos creen haber ganado'],
    ['condicional', '20 pedidos, 5 repartidores', '5 ganadores distintos'],
    ['ronda paralela', '8 pedidos, 3 repartidores', '3 asignados, sin repetir'],
    ['pago', '10 peticiones con una clave', '1 cobro y 1 evento'],
    ['deadlock', '2 transacciones cruzadas', 'una termina y la otra aborta'],
]))
add(table(['', 'Secuencial', 'Con hilos'], [
    ['Pedidos en vuelo', '1', 'hasta 4'],
    ['Error en un pedido', 'corta la ronda', 'se registra y los demás siguen'],
    ['Conexiones que usa', '1', 'hasta 4 de 10'],
    ['Quién recibe primero', 'el que pagó primero', 'sin orden garantizado'],
    ['Cuándo conviene', 'pocos pedidos', 'una fila que la ronda no alcanza a vaciar'],
]))
p('Las sesiones de WebSocket son el otro punto con hilos: dos hilos que escriben en la misma sesión a la vez pueden '
  'fallar, y por eso <code>TrackingHandler</code> la envuelve en <code>ConcurrentWebSocketSessionDecorator</code>.')

h3('limites', 'Lo que no hace')
add(table(['Límite', 'En producción'], [
    ['El proveedor de pagos es una tabla', f'webhooks firmados y conciliación (<a href="{M27}#webhooks">M27</a>)'],
    ['No hay cancelación ni reembolso', 'estados nuevos y una compensación por cada efecto'],
    ['Un solo local y distancia en línea recta', 'tiempo estimado por calles'],
    ['El reparto mira cada segundo y hasta 50 pedidos', 'reaccionar al evento y partir por zona'],
    ['Cuentas fijas con una contraseña', 'un proveedor de identidad y HTTPS'],
    ['Sin métricas ni trazas', 'largo de la outbox, pendientes del stream y pagos en PENDING (A14)'],
]))

add(repo_box('c2', 'Sube el proyecto a un repositorio propio, por ejemplo <code>c2-pedidos</code>, y pega aquí el '
             'enlace. Antes de subirlo, comprueba que <code>git status</code> no muestre <code>.env</code>.', [
    ('verify', 'Las 23 pruebas pasan con <code>mvn verify</code>.'),
    ('foto', 'Subiste una foto con la URL firmada y viste el 403 de la URL alterada.'),
    ('reparto', 'Con un repartidor y dos pedidos, uno esperó y se asignó al entregar el primero.'),
    ('pago', 'Cinco intentos de pago dejaron un solo cobro.'),
    ('replica', 'Mataste la réplica de tu conexión y el seguimiento siguió por la otra.'),
    ('cola', 'Con el worker detenido no se perdió nada y ningún aviso salió dos veces.'),
    ('hilos', 'Viste a la versión ingenua dar el mismo repartidor a dos pedidos.'),
]))

add(connect([
    ('A03, caché', 'Los patrones que aquí usas uno solo: <a href="a03-cache.html">A03</a> y '
     f'<a href="{M04}#stampede">la estampida en M04</a>, que este menú no protege.'),
    ('A07, Kubernetes', 'Las dos réplicas y el worker como Deployments, con probes sobre <code>/healthz</code>: '
     '<a href="a07-kubernetes.html">A07</a>.'),
    ('A09, colas', 'DLQ, reintentos y crecimiento del stream: <a href="a09-colas.html">A09</a>.'),
    ('A11 y A15', 'Un almacén de fotos con miniaturas en <a href="a11-album.html">A11</a>, y un cobro con Stripe en '
     'modo de prueba en <a href="a15-pagos.html">A15</a>.'),
    ('A14, observabilidad', 'Para ver la cola y los pagos pendientes sin consultar a mano: '
     '<a href="a14-observabilidad.html">A14</a>.'),
]))
