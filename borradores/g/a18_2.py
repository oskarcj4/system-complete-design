# A18, parte 2: el paso a paso.
from a18_comun import *  # noqa: F401,F403
from lib import why


def schema(name, chips, rows):
    ch = ''.join(f'<span class="schema-chip">{c}</span>' for c in chips)
    body = ''.join(f'<tr><td><code>{a}</code>{k}</td><td><code>{b}</code></td><td>{c}</td><td>{d}</td></tr>' for a, k, b, c, d in rows)
    return (f'<figure class="schema">\n<figcaption class="schema-head"><code class="schema-name">{name}</code>{ch}</figcaption>\n'
            '<div class="table-wrap">\n<table class="t t--schema">\n<thead><tr><th>Campo</th><th>Tipo</th><th>Restricciones</th>'
            f'<th>Para qué</th></tr></thead>\n<tbody>{body}</tbody>\n</table>\n</div>\n</figure>\n')


PK = '<span class="key">PK</span>'
FK = '<span class="key key--fk">FK</span>'


def paso1():
    out = h3('paso-base', 'Paso 1. Los topics y las tablas')
    out += p('Cuatro topics y seis tablas. Un <strong>topic</strong> es un log con nombre; se parte en '
             '<strong>particiones</strong>, y cada una es una secuencia que solo crece, numerada por '
             '<dfn data-term="offset">offset</dfn>. La <dfn data-term="partition-key">clave</dfn> de un mensaje decide '
             'en qué partición cae. El orden existe dentro de una partición y en ningún otro lado.')
    out += fig(2, particiones(), 'La clave es el id del cliente, así que todos sus hechos hacen fila en la misma '
               'partición. El reparto de la figura es de ejemplo: el real lo decide el hash de la clave.')
    out += p('Las seis particiones son el techo de paralelismo: dentro de un grupo cada partición la lee un solo '
             'consumidor, así que el séptimo worker no hace nada. Se pueden agregar particiones después, pero '
             'entonces la misma clave puede pasar a otra partición y su orden se corta '
             '(<a href="../modules/m07-mensajeria.html#kafka">M07</a>).')
    out += archivo('src/main/java/lab/cobros/Topics.java')
    out += archivo('src/main/java/lab/cobros/CobrosApplication.java')
    out += archivo('src/main/java/lab/cobros/CobrosProps.java')
    out += archivo('src/main/resources/application.yaml', 'yaml')
    out += p('En el lado del productor, <code>acks=all</code> espera a todas las réplicas al día y '
             '<code>enable.idempotence</code> evita duplicados por reintentos; en el del consumidor, '
             '<code>enable-auto-commit: false</code> y <code>ack-mode: manual-immediate</code> dejan la confirmación '
             'en tu código.')

    out += h3('paso-tablas', 'Las tablas')
    f = 'a18f3'
    b = [box(20, 20, 150, 56, 'customers', 'precio y versiones', 'db'),
         box(310, 20, 150, 56, 'issued_events', 'número por hecho', 'db'),
         box(600, 20, 150, 56, 'faults', 'fallas a pedido', 'db'),
         box(20, 140, 150, 56, 'charges', 'el cobro', 'db'),
         box(310, 140, 150, 56, 'processed_events', 'grupo y evento', 'db'),
         box(600, 140, 150, 56, 'period_totals', 'proyección', 'db'),
         edge(f, 'M308 48 H174', label='cliente', lx=240, ly=40),
         edge(f, 'M95 138 V80', label='cliente', lx=105, ly=114, anchor='start'),
         edge(f, 'M308 168 H174', dashed=True, label='misma transacción', lx=240, ly=160),
         edge(f, 'M462 168 H596', dashed=True, label='misma transacción', lx=530, ly=160)]
    out += fig(3, svg(f, 770, 214, 'Las seis tablas',
                      'customers guarda el precio y dos versiones; issued_events el número de cada hecho; charges los '
                      'cobros; processed_events la marca de cada grupo, escrita en la misma transacción que el cobro o '
                      'que el total del período; faults las fallas provocadas.', '\n'.join(b)),
               'Las flechas punteadas son lo que importa: la marca de procesado y su efecto se confirman juntos.')
    out += schema('processed_events', ['PostgreSQL'], [
        ('consumer', PK, 'text', 'NOT NULL', 'El grupo: <code>cobranza</code> o <code>reportes</code>.'),
        ('event_id', PK, 'text', 'NOT NULL', 'El hecho, no el mensaje.'),
        ('processed_at', '', 'timestamptz', 'DEFAULT now()', 'Para purgar lo más viejo que la retención del topic.'),
    ])
    out += schema('charges', ['PostgreSQL'], [
        ('id', PK, 'bigint', 'identidad', 'Orden de inserción.'),
        ('customer_id', FK, 'text', 'NOT NULL', 'A quién.'),
        ('period', '', 'text', 'sin UNIQUE, a propósito', 'El mes cobrado.'),
        ('amount_cents', '', 'integer', 'NOT NULL', 'El precio vigente al procesar.'),
        ('event_id, version, worker', '', 'text, bigint, text', 'NOT NULL', 'De qué evento salió y quién lo hizo.'),
    ])
    out += p('En un sistema real <code>charges</code> tendría <code>UNIQUE (customer_id, period)</code> como última '
             'defensa. Aquí no, para que cuando apagues el dedupe el duplicado se vea y se pueda contar.')
    out += archivo('src/main/resources/db/migration/V1__cobros.sql', 'sql')
    out += why('Tablas y topics los crea un proceso <code>migrate</code> que sale, y el broker tiene apagada la creación automática.',
               'Que Kafka cree el topic al primer envío, con las particiones por defecto, que es una sola.',
               'Un error de tipeo en el nombre de un topic ya no crea un topic vacío: ahora el envío falla por plazo.')
    return out


def paso2():
    out = h3('paso-publicar', 'Paso 2. Publicar un hecho')
    out += p('Un evento tiene dos identidades. El <strong>offset</strong> identifica el mensaje en el log. El '
             '<code>eventId</code> identifica el hecho: "el cobro de enero de cus-01". Si alguien pide el mismo '
             'cobro otra vez, hay un mensaje nuevo, con otro offset, y el mismo <code>eventId</code>. Además, cada '
             'evento lleva un número que cuenta los hechos de ese cliente, y que se usa en el paso 5.')
    out += fig(4, seq('a18f4', 'Publicar un cobro', 'curl pide la tanda; la api numera el evento en PostgreSQL y lo '
                      'publica con la clave del cliente. El broker confirma. Si el ack se pierde, el productor '
                      'reintenta con el mismo número de secuencia y el broker no lo escribe dos veces.',
                      [('curl', 'curl'), ('api', 'api'), ('db', 'PostgreSQL'), ('k', 'Kafka')],
                      [('curl', 'api', 'POST /api/cobros', 'req'),
                       ('api', 'db', 'número de cobro:cus-01', 'req'),
                       ('db', 'api', 'versión 1', 'res'),
                       ('api', 'k', 'send (secuencia 0)', 'req'),
                       ('k', 'api', 'ack perdido', 'fail'),
                       ('api', 'k', 'reintento (secuencia 0)', 'req'),
                       ('k', 'api', 'ack: ya estaba', 'res'),
                       ('api', 'curl', '202 publicados', 'res')]),
               'El reintento de la flecha roja lo hace el cliente de Kafka solo. Es el único duplicado que el '
               'productor idempotente sabe quitar.')
    out += table(['El productor idempotente', 'Qué pasa'], [
        ['Se pierde un ack y el cliente reintenta', 'Un solo mensaje en el log. Lo resuelve.'],
        ['Reintentos con varios envíos en vuelo', 'Conservan el orden dentro de la partición, con hasta 5 en vuelo.'],
        ['Tu código llama a <code>send</code> otra vez', 'Dos mensajes. No lo resuelve.'],
        ['El proceso se reinicia y vuelve a publicar', 'Dos mensajes: es otra sesión del productor.'],
        ['El consumidor procesa dos veces', 'No tiene nada que ver: es del lado que escribe.'],
    ])
    out += p('<span class="badge badge--doc">Documentado</span> El broker reconoce el reintento por el identificador '
             'del productor y un número de secuencia por partición. Las transacciones de Kafka amplían esto a '
             'escribir en varios topics y confirmar offsets a la vez, pero no alcanzan a una base de datos '
             '(<a href="../modules/m07-mensajeria.html#semanticas">M07</a>).')
    out += archivo('src/main/java/lab/cobros/Event.java')
    out += archivo('src/main/java/lab/cobros/EventCodec.java')
    out += archivo('src/main/java/lab/cobros/Publisher.java')
    out += archivo(JAVA + 'api/EventIssuer.java')
    out += archivo(JAVA + 'api/UnknownCustomerException.java')
    out += archivo(JAVA + 'api/BillingController.java')
    out += p('La api escribe en la base y después publica. Si muere entre las dos cosas, el número quedó repartido y '
             'el mensaje no salió: pedir la tanda otra vez publica el mismo evento, con el mismo número. Sirve porque '
             'hay alguien que puede repetir el pedido. Cuando no lo hay, se usa una '
             '<dfn data-term="outbox">outbox</dfn>, la de la guía A09.')
    out += why('Publicar y esperar la confirmación de cada mensaje antes de responder 202.',
               'Llamar a <code>send</code> y olvidarse, que responde antes y no se entera de los que fallan.',
               'Con Kafka caído, la request tarda hasta 20&#8239;s (<code>delivery.timeout.ms</code>) y responde 500.')
    return out


def paso3():
    out = h3('paso-consumir', 'Paso 3. Cobrar y recién después confirmar')
    out += p('Los workers forman un <dfn data-term="consumer-group">grupo de consumo</dfn> llamado '
             '<code>cobranza</code>. El grupo guarda, por partición, hasta dónde llegó. Cada worker recibe un lote con '
             '<code>poll()</code>, procesa y confirma el offset. Entre el cobro y la confirmación hay una ventana: si '
             'el proceso muere ahí, el mensaje vuelve a llegar. Eso es '
             '<dfn data-term="at-least-once">al menos una vez</dfn>, y es lo que se elige.')
    out += p('Lo que hace que la repetición no se note es la tabla de procesados. La marca y el cobro van en la '
             'misma transacción de PostgreSQL: o existen los dos o ninguno. Eso es idempotencia del consumidor, y '
             'junto con la entrega repetida da <dfn data-term="exactly-once-efectivo">exactamente una vez efectivo</dfn>.')
    out += fig(5, seq('a18f5', 'La marca y el cobro en una transacción', 'El worker recibe el evento, inserta la marca '
                      'y el cobro en una transacción y muere antes de confirmar el offset. El mensaje vuelve, la marca '
                      'ya existe y no se cobra de nuevo.',
                      [('k', 'Kafka'), ('w', 'worker'), ('db', 'PostgreSQL')],
                      [('k', 'w', 'offset 4', 'req'),
                       ('w', 'db', 'marca + cobro, COMMIT', 'req'),
                       ('cut', 'el worker muere antes de confirmar'),
                       ('k', 'w', 'offset 4 otra vez', 'async'),
                       ('w', 'db', 'INSERT marca: ya existe', 'req'),
                       ('db', 'w', '0 filas', 'res'),
                       ('w', 'k', 'commit del offset 5', 'req')]),
               'El offset que se confirma es el del siguiente mensaje a leer, por eso después del 4 se guarda 5.')
    out += p('Esto funciona porque el efecto está en la misma base que la marca. Si el cobro fuera una llamada a una '
             'pasarela, la base no podría deshacerla: ahí hace falta además una <code>Idempotency-Key</code> en la '
             'pasarela, que es el tema de la guía A15.')
    out += archivo(JAVA + 'worker/Processor.java')
    out += archivo(JAVA + 'worker/OutOfOrderException.java')
    out += archivo(JAVA + 'worker/RecordHandler.java')
    out += archivo(JAVA + 'worker/SequentialListener.java')
    out += why('Confirmar cada offset a mano, después del commit de la base.',
               'El auto commit del cliente, que confirma por tiempo aunque el cobro haya fallado.',
               'Un commit por mensaje es un viaje al broker por mensaje. Con mucho volumen se confirma por lote, y una caída repite más.')
    return out


def paso4():
    out = h3('paso-reintentos', 'Paso 4. Los topics de reintento')
    out += p('Cuando el banco no responde, esperar en el lugar detiene a todos los clientes de esa partición. La '
             'alternativa es copiar el mensaje a otro topic con una hora de vencimiento, confirmar el original y '
             'seguir. Dos escalones, 5 y 30 segundos, y después la <dfn data-term="dlq">DLQ</dfn>: tres intentos en '
             'total. Es el <dfn data-term="backoff">backoff</dfn> puesto en topics.')
    out += fig(6, lib.flow('a18f6', 'El recorrido de un mensaje que falla', 'El mensaje pasa del topic cobros al '
                           'primer reintento a los 5 segundos, al segundo a los 30 y a la DLQ al tercer fallo.',
                           [('cobros', 'intento 1'), ('cobros.reintento.1', 'espera 5 s'),
                            ('cobros.reintento.2', 'espera 30 s'), ('cobros.dlq', 'alguien lo mira')], 'queue'),
               'Cada flecha es un mensaje nuevo en otro topic y una confirmación del anterior.')
    out += p('Kafka no tiene entrega diferida. El consumidor del topic de reintento mira la cabecera '
             '<code>no-antes-de</code> y, si falta tiempo, devuelve el mensaje con <code>nack</code> y pausa ese '
             'listener mientras sigue llamando a <code>poll()</code> para no perder su lugar en el grupo. Como todos '
             'los mensajes de un topic esperan lo mismo, el primero es siempre el que vence antes. Por eso hay un '
             'topic por plazo.')
    out += p('No todo lo que falla se reintenta igual. Si lo que falla es la base, el siguiente mensaje también va a '
             'fallar: se espera en el lugar. Si falla el banco para un cliente, se aparta. Si el mensaje no se puede '
             'leer, va a la DLQ sin reintentos: es un <dfn data-term="poison">mensaje envenenado</dfn>.')
    out += archivo(JAVA + 'worker/Router.java')
    out += archivo(JAVA + 'worker/RetryListeners.java')
    out += archivo(JAVA + 'worker/ErrorHandlingConfig.java')
    out += p('<span class="badge badge--doc">Documentado</span> Sin ese bean, el <code>DefaultErrorHandler</code> de '
             'Spring Kafka hace hasta diez entregas seguidas y después sigue de largo dejando solo un log: un '
             'mensaje perdido sin que nada lo cuente. Spring Kafka también trae <code>@RetryableTopic</code>, que '
             'arma estos topics por ti; aquí están escritos a mano para que veas cada envío.')
    out += why('Primero publicar la copia y esperar su confirmación; después confirmar el offset original.',
               'Confirmar primero, que pierde el mensaje si el envío de la copia falla.',
               'Si el proceso muere entre las dos cosas, el mensaje queda en los dos topics. La tabla de procesados lo absorbe.')
    return out


def paso5():
    out = h3('paso-orden', 'Paso 5. El reintento rompe el orden')
    out += p('El orden por clave vale dentro de una partición de un topic. Al copiar un mensaje a otro topic, el '
             'siguiente del mismo cliente se procesa antes. Si el que falló era un cambio de precio y el siguiente '
             'un cobro, el cobro sale con el precio viejo y nadie ve un error '
             '(<a href="../modules/m07-mensajeria.html#dlq">M07</a>).')
    out += fig(7, seq('a18f7', 'El cobro se adelanta', 'El cambio de precio falla y pasa al reintento. El cobro que '
                      'venía detrás se procesa antes y usa el precio viejo. Con la guardia de versiones, el cobro '
                      'también se reintenta y sale con el precio nuevo.',
                      [('t', 'cobros'), ('w', 'worker'), ('r', 'reintento.1')],
                      [('t', 'w', 'precio v1', 'req'), ('w', 'r', 'precio v1 falló', 'fail'),
                       ('t', 'w', 'cobro v2', 'req'), ('note', 'w', 'sin guardia: cobra 990'),
                       ('note', 'w', 'con guardia: falta la v1'), ('w', 'r', 'cobro v2 espera', 'async'),
                       ('r', 'w', 'precio v1 (5 s)', 'req'), ('r', 'w', 'cobro v2: 1990', 'req')]),
               'Los dos quedan en el mismo topic de reintento, en el orden en que salieron.')
    out += p('La guardia es el interruptor <code>ORDER_GUARD</code>: la base recuerda la última versión aplicada de '
             'cada cliente, y un evento con un salto de versión se rechaza y se reintenta. El rechazo ocurre dentro '
             'de la transacción, así que la marca de procesado también se deshace. Viene apagada para que primero '
             'veas el error.')
    out += p('Tiene un precio. Si el evento que falta termina en la DLQ, todos los siguientes de ese cliente van '
             'detrás de él. Es correcto, porque cobrar sin el cambio de precio sería peor, y por eso la DLQ se mira '
             'y se reinyecta en orden.')
    out += why('Numerar los hechos de cada cliente y que el consumidor rechace los saltos.',
               'Bloquear la partición hasta que el banco vuelva, que detiene a los demás clientes que comparten partición.',
               'Un número que se reparte y nunca se publica deja un hueco que frena al cliente. Por eso el paso 2 reutiliza el número al repetir el pedido.')
    return out


def paso6():
    out = h3('paso-dlq', 'Paso 6. La DLQ y la reinyección')
    out += p('Una DLQ en Kafka es un topic más. No se puede borrar un mensaje de un log, así que "sacarlo" es mover '
             'el offset del grupo que la vacía. Lo que está antes del offset ya se reinyectó; lo que está después, '
             'espera.')
    f = lanes('a18f8', 'La DLQ es un log con un marcador',
              'Cuatro mensajes en cobros.dlq. Los dos primeros ya se reinyectaron; el offset confirmado por el grupo '
              'dlq-replay apunta al tercero. La api muestra solo los dos últimos.',
              [('cobros.dlq', [('offset 0|reinyectado', 'dg-box'), ('offset 1|reinyectado', 'dg-box'),
                               ('offset 2|pendiente', 'dg-warnbox'), ('offset 3|pendiente', 'dg-warnbox')]),
               ('dlq-replay', [('', 'dg-box'), ('', 'dg-box'), ('confirmado: 2', 'dg-box--em'), ('', 'dg-box')])])
    out += fig(8, f, 'Reinyectar publica los pendientes en <code>cobros</code>, sin las cabeceras de intentos, y '
               'recién después confirma el offset.')
    out += archivo(JAVA + 'api/DlqService.java')
    out += why('Reinyectar al topic principal, después de arreglar la causa.',
               'Un consumidor que reinyecta solo cada tanto, que con un mensaje envenenado es un bucle sin fin.',
               'Reinyectar un envenenado lo devuelve a la DLQ. Y una DLQ sin alerta es un lugar donde los cobros se pierden despacio.')
    return out


def paso7():
    out = h3('paso-grupos', 'Paso 7. Otro grupo, los scripts y volver atrás')
    out += p('Un log no entrega y borra: cada grupo lee todo y guarda su propia posición. El grupo '
             '<code>reportes</code> cuenta los cobros pedidos por período sin que la api ni los workers se enteren. Es '
             '<dfn data-term="pubsub">publicar y suscribirse</dfn>, con memoria. Y como la posición es solo un número, '
             'se puede mover hacia atrás para reconstruir su tabla.')
    out += fig(9, lanes('a18f9', 'Dos grupos, dos posiciones', 'Una partición con cinco mensajes. El grupo cobranza '
                        'confirmó hasta el offset 3 y tiene lag 2. El grupo reportes confirmó hasta 5 y no tiene lag.',
                        [('partición 0', [(f'offset {i}|cobro', 'queue') for i in range(5)]),
                         ('cobranza', [('', 'dg-box'), ('', 'dg-box'), ('', 'dg-box'), ('confirmado: 3', 'dg-box--em'), ('lag 2', 'dg-warnbox')]),
                         ('reportes', [('', 'dg-box'), ('', 'dg-box'), ('', 'dg-box'), ('', 'dg-box'), ('confirmado: 5', 'dg-ok')])]),
               'El <dfn data-term="consumer-lag">lag</dfn> de una partición es el final del log menos lo confirmado.')
    out += archivo(JAVA + 'reports/ReportsListener.java')
    out += archivo('scripts/lib.sh', 'bash')
    out += archivo('scripts/grupo.sh', 'bash')
    out += archivo('scripts/ver.sh', 'bash')
    out += archivo('scripts/reprocesar.sh', 'bash')
    out += archivo('scripts/retencion.sh', 'bash')
    out += p('La <strong>retención</strong> borra mensajes por antigüedad o tamaño, se hayan leído o no. Por '
             'defecto son 7 días <span class="badge badge--doc">Documentado</span>. Volver atrás solo llega hasta ahí, '
             'y un grupo cuyo lag supera la retención pierde mensajes sin ningún error.')
    out += why('Reprocesar borrando la proyección y sus marcas y moviendo el offset, con el grupo detenido.',
               'Crear un grupo nuevo con otro nombre, que también sirve y deja el anterior para comparar.',
               'Mover el offset del grupo <code>cobranza</code> con el dedupe apagado cobra todo otra vez.')

    out += h3('paso-arranque', 'Paso 8. Arrancar y mirar el camino')
    out += code('bash', '''docker compose up -d --build
source scripts/lib.sh
kafka kafka-topics.sh --describe --topic cobros
curl -s -X POST localhost:8080/api/cobros -H 'Content-Type: application/json' -d '{"periodo":"2027-01"}'
curl -s localhost:8080/api/informe
bash scripts/grupo.sh''')
    out += p('Tiene que aparecer el topic con <code>PartitionCount: 6</code>, después '
             '<code>{"publicados":30}</code>, y un informe con 30 cobros, 30 distintos, 0 duplicados y '
             '29&#8239;700 centavos (30 × 990), con 30 eventos de 2027-01 en <code>reportes</code>. Si el informe '
             'muestra menos, todavía están procesando: repítelo. <code>grupo.sh</code> lista las 6 particiones con '
             '<code>LAG</code> en 0, y la suma de la columna <code>LOG-END-OFFSET</code> es 30.')
    out += fig('9b', lib.flow('a18f22', 'El camino de una tanda', 'La api publica 30 eventos, las 6 particiones los '
                              'guardan, el grupo cobranza confirma sus offsets y el informe muestra el total.',
                              [('POST /api/cobros', '30 publicados'), ('6 particiones', 'suman 30'),
                               ('cobranza', 'lag 0'), ('informe', '29 700 centavos')], 'queue'),
               'Los cuatro lugares donde mirar antes de provocar nada.')
    out += why('Comprobar primero el camino feliz, con el informe y el lag.',
               'Empezar por las fallas, sin saber cómo se ve el sistema sano.',
               'Un puerto ocupado (8080, 9092, 5436 o 6435) impide arrancar ese servicio: mira <code>docker compose ps</code>.')
    return out


from a18_1 import particiones  # noqa: E402


def build():
    return h2('paso-a-paso', 'Paso a paso') + paso1() + paso2() + paso3() + paso4() + paso5() + paso6() + paso7()
