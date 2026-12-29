# Figuras de A24.
from lib import svg, seq, text, figure, E


def rect(x, y, w, h, cls='dg-box', layer=None, part=None):
    if layer:
        r = f'<rect class="dg-layer" style="--c: var(--l-{layer})" x="{x}" y="{y}" width="{w}" height="{h}" rx="8"/>'
    else:
        r = f'<rect class="{cls}" x="{x}" y="{y}" width="{w}" height="{h}" rx="8"/>'
    return r


def node(x, y, w, h, label, subs=(), layer='service', cls='dg-box'):
    out = [rect(x, y, w, h, cls, layer)]
    cx = x + w / 2
    top = y + h / 2 - 8 * len(subs)
    out.append(text(cx, top + 4, label, 'dg-label', 'middle'))
    for i, s in enumerate(subs):
        out.append(text(cx, top + 22 + 15 * i, s, 'dg-tiny', 'middle'))
    return ''.join(out)


def arrow(fid, d, dashed=False):
    da = ' stroke-dasharray="6 4"' if dashed else ''
    return f'<path class="dg-edge"{da} d="{d}" marker-end="url(#{fid}a)"/>'


def fig(fid, h, title, desc, body, caption, n):
    return figure(svg(fid, 770, h, title, desc, ''.join(body)), f'<b>Figura A24.{n}.</b> {caption}')


def arquitectura():
    f = 'a24f1'
    b = [node(20, 110, 100, 60, 'Cliente', ['curl'], 'client'),
         node(180, 110, 120, 60, 'api', ['Spring :8080'], 'service'),
         node(400, 20, 150, 60, 'PostgreSQL', ['tras PgBouncer'], 'db'),
         node(400, 200, 150, 60, 'Redis', ['tl:{id}, fanout'], 'cache'),
         node(630, 110, 120, 60, 'worker', ['fan-out'], 'service'),
         arrow(f, 'M122 140 H176'),
         arrow(f, 'M262 108 L396 56'), text(300, 62, 'tweet + outbox', anchor='middle'),
         arrow(f, 'M262 172 L396 224'), text(290, 222, 'leer timeline', anchor='middle'),
         arrow(f, 'M626 120 L554 62'), text(636, 78, 'outbox, seguidores'),
         arrow(f, 'M626 162 L554 218'), text(636, 204, 'stream, timelines')]
    return fig(f, 280, 'La arquitectura de Mini Twitter',
               'El cliente llama a la api. La api guarda el tweet y su pedido de fan-out en PostgreSQL y lee las timelines de Redis. '
               'El worker toma el pedido de la outbox, lo pasa por un stream de Redis, pide los seguidores a PostgreSQL y escribe las timelines.',
               b, 'La api escribe el tweet y contesta. El reparto lo hace el worker después.', 1)


def bits():
    f = 'a24f2'
    b = [rect(20, 50, 90, 60, layer='queue'), rect(110, 50, 420, 60, layer='service'),
         rect(530, 50, 100, 60, layer='db'), rect(630, 50, 120, 60, layer='cache'),
         text(65, 85, 'signo 0', 'dg-small', 'middle'),
         text(320, 78, 'milisegundos desde la época', 'dg-label', 'middle'),
         text(320, 98, '41 bits: 69.7 años', 'dg-tiny', 'middle'),
         text(580, 78, 'worker', 'dg-label', 'middle'), text(580, 98, '10 bits: 1024', 'dg-tiny', 'middle'),
         text(690, 78, 'secuencia', 'dg-label', 'middle'), text(690, 98, '12 bits: 4096', 'dg-tiny', 'middle'),
         text(20, 34, 'Un id es un long: ordenar por id es ordenar por momento de creación', 'dg-group'),
         text(20, 140, 'id = (ms - 1288834974657) << 22 | worker << 12 | secuencia', 'dg-small dg-mono')]
    return fig(f, 160, 'Los 64 bits de un id Snowflake',
               'Un bit de signo en cero, 41 bits de milisegundos desde el 4 de noviembre de 2010, 10 bits de id de worker y 12 de secuencia.',
               b, 'El tiempo va en los bits altos.', 2)


def lease():
    f = 'a24f3'
    b = [node(20, 30, 150, 60, 'Proceso api', ['arranca'], 'service'),
         node(300, 20, 170, 80, 'snowflake_workers', ['worker_id, owner', 'expires_at, last_ms'], 'db'),
         node(600, 30, 150, 60, 'Proceso worker', ['arranca'], 'service'),
         arrow(f, 'M172 50 H296'), text(234, 42, 'alquila el 0', anchor='middle'),
         arrow(f, 'M598 50 H474'), text(536, 42, 'alquila el 1', anchor='middle'),
         arrow(f, 'M172 78 H296', True), text(234, 96, 'renueva c/10 s', anchor='middle'),
         text(20, 130, 'Sin renovar en 30 s, el id queda libre; quien lo tome no emite antes de last_ms.', 'dg-small')]
    return fig(f, 150, 'El id de worker se alquila',
               'Cada proceso toma un id de worker libre en una tabla de PostgreSQL y lo renueva cada 10 segundos. Un lease vence a los 30 segundos.',
               b, 'Dos procesos vivos no pueden tener el mismo id.', 3)


def tablas():
    f = 'a24f4'
    b = [node(20, 20, 170, 66, 'users', ['followers_count', 'celebrity'], 'db'),
         node(300, 20, 170, 66, 'follows', ['PK seguidor, seguido', 'índice al revés'], 'db'),
         node(20, 140, 170, 66, 'tweets', ['PK id Snowflake', 'deleted_at'], 'db'),
         node(300, 140, 170, 66, 'fanout_outbox', ['PK tweet_id'], 'queue'),
         node(580, 20, 170, 66, 'likes', ['PK usuario, tweet'], 'db'),
         node(580, 140, 170, 66, 'tweet_counts', ['likes'], 'db'),
         arrow(f, 'M298 53 H194'), arrow(f, 'M105 138 V90'), arrow(f, 'M298 173 H194'),
         arrow(f, 'M665 90 V136', True), text(678, 118, 'resumen'),
         text(20, 236, 'Además: snowflake_workers (lease de ids) y counter_batches (lotes ya aplicados).', 'dg-small')]
    return fig(f, 250, 'Las tablas',
               'users, follows y tweets son la verdad. fanout_outbox guarda lo pendiente de repartir. likes es la verdad de los likes y tweet_counts su resumen.',
               b, 'Todo lo que está en Redis se puede reconstruir desde estas tablas, salvo las sumas sin volcar, que se recuentan.', 4)


def publicar():
    s = seq('a24f5', 'Publicar un tweet', 'La api inserta el tweet y la fila de outbox en una transacción, agrega el id a la timeline del autor y contesta. Después el worker publica en el stream y reparte.',
            [('c', 'Cliente'), ('a', 'api'), ('p', 'PostgreSQL'), ('r', 'Redis'), ('w', 'worker')],
            [('c', 'a', 'POST /api/tweets', 'req'), ('a', 'p', 'tweet + outbox', 'req'), ('a', 'r', 'ZADD autor', 'req'),
             ('a', 'c', '201 + id', 'res'), ('w', 'p', 'lee outbox', 'req'), ('w', 'r', 'XADD fanout', 'async'),
             ('w', 'r', 'XREADGROUP', 'req'), ('w', 'p', 'seguidores', 'req'), ('w', 'r', 'ZADD por página', 'req'),
             ('w', 'r', 'XACK', 'req')])
    return figure(s, '<b>Figura A24.5.</b> El 201 no espera al fan-out.')


def zset():
    f = 'a24f6'
    b = [text(20, 24, 'tl:7, un sorted set con todos los puntajes en 0', 'dg-group dg-mono')]
    cols = [('0000000000000000000', 'centinela'), ('2105447600747868202', 'tweet'),
            ('2105447600747872298', 'tweet'), ('2105447601000000000', 'el más nuevo')]
    for i, (m, s) in enumerate(cols):
        x = 20 + i * 185
        b.append(rect(x, 40, 172, 60, layer='cache'))
        b.append(text(x + 86, 66, m, 'dg-tiny dg-mono', 'middle'))
        b.append(text(x + 86, 86, s, 'dg-tiny', 'middle'))
    b += [arrow(f, 'M720 130 H60'), text(385, 150, 'ZREVRANGEBYLEX: del más nuevo al más viejo', 'dg-small', 'middle'),
          text(20, 176, 'Repetir un ZADD no cambia nada. El recorte saca por la izquierda: lo más viejo.', 'dg-small')]
    return fig(f, 190, 'La timeline en Redis',
               'Los miembros son ids rellenados a 19 cifras, así que el orden de texto coincide con el orden numérico. El centinela cero marca que la timeline existe.',
               b, 'Con puntaje 0, Redis ordena por el texto del miembro.', 6)


def fanout():
    f = 'a24f7'
    b = [node(20, 70, 130, 60, 'Entrada', ['tweetId, autor'], 'queue'),
         node(230, 20, 150, 60, 'Página 1', ['seguidores 3 a 27'], 'service'),
         node(230, 120, 150, 60, 'Página 2', ['seguidores 28 a 42'], 'service'),
         node(470, 20, 140, 60, 'Lua', ['25 timelines'], 'cache'),
         node(470, 120, 140, 60, 'Lua', ['15 timelines'], 'cache'),
         node(660, 70, 90, 60, 'XACK', ['al final'], 'queue'),
         arrow(f, 'M152 90 L226 56'), arrow(f, 'M305 82 V116'), arrow(f, 'M382 50 H466'), arrow(f, 'M382 150 H466'),
         arrow(f, 'M612 150 L656 112'),
         text(20, 210, 'El script solo escribe en timelines que existen: quien no lee hace semanas no ocupa memoria.', 'dg-small')]
    return fig(f, 225, 'El fan-out por páginas',
               'Los seguidores se leen por páginas de 25 y cada página es un script de Lua. La entrada se confirma cuando todas terminaron.',
               b, 'La segunda página empieza donde terminó la primera.', 7)


def lectura():
    f = 'a24f8'
    b = [node(20, 20, 190, 60, 'tl:{yo} en Redis', ['lo que repartió el fan-out'], 'cache'),
         node(20, 120, 190, 60, 'PostgreSQL', ['tweets de famosas'], 'db'),
         node(290, 70, 150, 60, 'Mezcla', ['por id, sin repetir'], 'service'),
         node(520, 70, 110, 60, 'Hidratar', ['1 consulta'], 'service'),
         node(690, 70, 60, 60, '20', ['ids'], 'client'),
         arrow(f, 'M212 50 L286 88'), arrow(f, 'M212 150 L286 112'), arrow(f, 'M442 100 H516'), arrow(f, 'M632 100 H686'),
         text(20, 210, 'El filtro de borrados y de cuentas que ya no sigues va en la consulta que hidrata.', 'dg-small')]
    return fig(f, 225, 'La lectura híbrida',
               'Se juntan los ids de la timeline de Redis con los tweets recientes de las cuentas famosas seguidas, se ordenan por id y se hidratan en una sola consulta.',
               b, 'Dos fuentes, un solo orden.', 8)


def rebuild():
    s = seq('a24f9', 'Reconstruir sin perder lo que llega en medio',
            'La api abre la timeline con el centinela antes de consultar la base. Un fan-out que llega en medio ya encuentra la clave y escribe en ella.',
            [('a', 'api'), ('r', 'Redis'), ('p', 'PostgreSQL'), ('w', 'worker')],
            [('a', 'r', 'SET tllock NX', 'req'), ('a', 'r', '1. abrir: ZADD centinela', 'req'),
             ('a', 'p', '2. consultar ids', 'req'), ('w', 'r', 'ZADD tweet nuevo', 'async'),
             ('p', 'a', 'ids', 'res'), ('a', 'r', '3. ZADD ids', 'req'), ('a', 'r', '4. SET tlok', 'req')])
    return figure(s, '<b>Figura A24.9.</b> Primero se abre, después se consulta.')


def borrar():
    f = 'a24f10'
    b = [node(20, 40, 190, 70, 'timeline', ['ids 101, 102, 103'], 'cache'),
         node(290, 40, 200, 70, 'consulta que hidrata', ['deleted_at IS NULL', 'y todavía lo sigo'], 'db'),
         node(570, 40, 180, 70, 'respuesta', ['101 y 103'], 'client'),
         arrow(f, 'M212 75 H286'), arrow(f, 'M492 75 H566'),
         text(20, 140, '102 se borró: su id sigue en millones de copias posibles, pero ninguna lectura lo devuelve.', 'dg-small')]
    return fig(f, 155, 'Borrar y dejar de seguir se resuelven al leer',
               'La timeline conserva el id del tweet borrado; la consulta que trae el texto lo descarta.',
               b, 'No se persiguen las copias.', 10)


def contadores():
    f = 'a24f11'
    b = [node(20, 30, 120, 60, 'PUT like', ['api'], 'client'),
         node(200, 30, 130, 60, 'likes', ['fila, la verdad'], 'db'),
         node(390, 30, 150, 60, 'likes:pending', ['HINCRBY +1'], 'cache'),
         node(390, 140, 150, 60, 'likes:flushing', ['batch = uuid'], 'cache'),
         node(600, 140, 150, 60, 'tweet_counts', ['+ lote, 1 vez'], 'db'),
         arrow(f, 'M142 60 H196'), arrow(f, 'M332 60 H386'), arrow(f, 'M465 92 V136'), text(478, 118, 'RENAME, c/1 s'),
         arrow(f, 'M542 170 H596'), arrow(f, 'M265 92 V224 H675 V204', True),
         text(300, 242, 'conciliación: recontar desde likes, c/30 s', 'dg-small')]
    return fig(f, 260, 'Contadores con write-behind',
               'El like se guarda como fila y suma en un hash de Redis. Cada segundo el hash se renombra a un lote con id, que se aplica una sola vez en PostgreSQL. La conciliación recuenta desde la tabla likes.',
               b, 'La fila es la verdad; el número es un resumen que se puede rehacer.', 11)


def falla_worker():
    s = seq('a24f12', 'El worker muere a mitad del fan-out',
            'El worker escribe la primera página y muere. La entrada queda pendiente. Al arrancar de nuevo, la reclama y repite las dos páginas sin duplicar.',
            [('r', 'Redis'), ('w', 'worker'), ('p', 'PostgreSQL')],
            [('r', 'w', 'entrada', 'req'), ('w', 'r', 'ZADD página 1', 'req'), ('note', 'w', 'halt'),
             ('note', 'r', '1 pendiente'), ('w', 'r', 'XCLAIM a los 10 s', 'req'), ('w', 'r', 'ZADD página 1 (igual)', 'req'),
             ('w', 'r', 'ZADD página 2', 'req'), ('w', 'r', 'XACK', 'req')])
    return figure(s, '<b>Figura A24.13.</b> Repetir la página 1 no duplica.')


def falla_reloj():
    f = 'a24f13'
    b = [f'<path class="dg-edge" d="M30 70 H730" marker-end="url(#{f}a)"/>',
         '<circle cx="430" cy="70" r="6" class="dg-arrow"/>', '<circle cx="170" cy="70" r="6" class="dg-arrow"/>',
         text(430, 46, 'lastMs', 'dg-label', 'middle'), text(170, 46, 'reloj, 60 s atrás', 'dg-label', 'middle'),
         rect(150, 90, 300, 40, 'dg-bad'), text(300, 115, 'aquí ya se emitieron ids: 503', 'dg-small', 'middle'),
         rect(460, 90, 260, 40, 'dg-ok'), text(590, 115, 'aquí se vuelve a emitir', 'dg-small', 'middle')]
    return fig(f, 150, 'El reloj que retrocede',
               'Si el reloj queda detrás del último milisegundo usado, el generador rechaza emitir hasta que lo alcance.',
               b, 'Es mejor no publicar durante un rato que repetir un id.', 14)


def falla_contador():
    f = 'a24f14'
    b = [node(20, 30, 160, 60, 'likes', ['20 filas'], 'db'),
         node(240, 30, 160, 60, 'likes:pending', ['DEL: se perdió'], 'cache', 'dg-bad'),
         node(460, 30, 130, 60, 'se muestra', ['0'], 'client'),
         node(240, 130, 160, 60, 'conciliación', ['count(*)'], 'service'),
         node(460, 130, 130, 60, 'se muestra', ['20'], 'client'),
         arrow(f, 'M182 60 H236'), arrow(f, 'M402 60 H456'), arrow(f, 'M100 92 V160 H236'), arrow(f, 'M402 160 H456')]
    f_ = fig(f, 205, 'El contador perdido',
             'Las 20 filas de likes existen, las sumas pendientes se borran y el número queda en 0 hasta que la conciliación recuenta.',
             b, 'Se pierde el resumen, no los likes.', 15)
    return f_


def falla_timeline():
    f = 'a24f15'
    b = [node(20, 40, 150, 60, 'DEL tl:3', ['Redis la olvida'], 'cache', 'dg-bad'),
         node(230, 40, 150, 60, 'GET timeline', ['¿existen las 2?'], 'service'),
         node(440, 40, 150, 60, 'reconstruir', ['desde follows'], 'db'),
         node(640, 40, 110, 60, '200', ['completa'], 'client'),
         arrow(f, 'M172 70 H226'), arrow(f, 'M382 70 H436'), arrow(f, 'M592 70 H636')]
    return fig(f, 130, 'El timeline vacío',
               'Si la clave falta, la lectura no devuelve una lista vacía: reconstruye desde la base.',
               b, 'Vacía y perdida no son lo mismo: el centinela las distingue.', 16)


def pruebas():
    f = 'a24f16'
    rows = [('SnowflakeTest', 'reloj falso, sin base', '4'), ('TimelineTest', 'fan-out, borrado, híbrido', '5'),
            ('FanoutTest', 'worker muerto, dormidos', '2'), ('CounterTest', 'volcado y conciliación', '4'),
            ('ConcurrencyTest', 'N hilos a la vez', '5')]
    b = []
    for i, (n, s, c) in enumerate(rows):
        y = 16 + i * 42
        b += [rect(20, y, 730, 34, layer='service'), text(32, y + 22, n, 'dg-label'),
              text(260, y + 22, s, 'dg-small'), text(738, y + 22, c + ' pruebas', 'dg-small', 'end')]
    return fig(f, 230, 'Las veinte pruebas', 'Cinco clases de prueba con 4, 5, 2, 4 y 5 pruebas.', b,
               'Todas menos la primera usan PostgreSQL y Redis en contenedores.', 12)


def cas():
    f = 'a24f17'
    b = [node(20, 20, 140, 56, 'Hilo A', ['lee (ms, 4)'], 'service'),
         node(20, 110, 140, 56, 'Hilo B', ['lee (ms, 4)'], 'service'),
         node(300, 62, 170, 60, 'AtomicLong', ['ms << 12 | seq'], 'cache'),
         node(580, 20, 170, 56, 'A gana', ['CAS 4 -> 5'], 'service', 'dg-ok'),
         node(580, 110, 170, 56, 'B reintenta', ['ya no es 4'], 'service', 'dg-warnbox'),
         arrow(f, 'M162 48 L296 80'), arrow(f, 'M162 138 L296 104'), arrow(f, 'M472 80 L576 48'), arrow(f, 'M472 104 L576 138')]
    return fig(f, 185, 'compareAndSet en el generador',
               'Dos hilos leen el mismo estado; solo uno logra cambiarlo y el otro vuelve a leer.',
               b, 'Milisegundo y secuencia en un solo long: se cambian juntos o no se cambian.', 17)


def paralelo():
    f = 'a24f18'
    b = [text(20, 30, 'Tradicional', 'dg-group'), text(20, 120, 'Con hilos', 'dg-group')]
    for i in range(4):
        x = 150 + i * 150
        b += [rect(x, 14, 140, 28, layer='service'), text(x + 70, 33, f'página {i + 1}', 'dg-small', 'middle')]
    for i in range(4):
        y = 80 + i * 36
        x = 150 + i * 30
        b += [rect(x, y, 140, 28, layer='cache'), text(x + 70, y + 19, f'página {i + 1}', 'dg-small', 'middle')]
    b += [arrow(f, 'M150 238 H740'), text(445, 256, 'tiempo (esquema, sin escala)', 'dg-tiny', 'middle'),
          text(480, 150, 'XACK solo cuando', 'dg-small'), text(480, 168, 'terminaron todas', 'dg-small')]
    return fig(f, 270, 'Páginas en serie y en paralelo',
               'En la versión tradicional cada página espera a la anterior; en la de hilos las escrituras se solapan.',
               b, 'Las lecturas de seguidores siguen en orden; lo que se solapa son las escrituras.', 18)


def volcado():
    f = 'a24f19'
    b = [node(20, 20, 160, 56, 'Volcado 1', ['lote 7f3a'], 'service'),
         node(20, 110, 160, 56, 'Volcado 2', ['lote 7f3a'], 'service'),
         node(300, 65, 170, 60, 'counter_batches', ['PK batch_id'], 'db'),
         node(580, 20, 170, 56, '1 inserta', ['suma y commit'], 'service', 'dg-ok'),
         node(580, 110, 170, 56, '2 espera', ['0 filas: no suma'], 'service', 'dg-warnbox'),
         arrow(f, 'M182 48 L296 80'), arrow(f, 'M182 138 L296 110'), arrow(f, 'M472 80 L576 48'),
         arrow(f, 'M472 110 L576 138')]
    return fig(f, 185, 'Dos volcados con el mismo lote',
               'Los dos volcados insertan el mismo id de lote. La clave primaria deja pasar a uno; el otro espera su commit y no inserta nada.',
               b, 'La clave primaria del lote es el árbitro.', 19)
