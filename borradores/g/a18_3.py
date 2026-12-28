# A18, parte 3: decisiones, comprobación, hilos, repositorio y conexiones.
from a18_comun import *  # noqa: F401,F403

POST = "curl -s -X POST localhost:8080/api/cobros -H 'Content-Type: application/json' -d '{\"periodo\":\"2027-01\"}'"
CERO = 'Antes: <code>docker compose down -v &amp;&amp; docker compose up -d</code>.'


def pre(cmd):
    return code('bash', cmd)


def pasos(n, titulo, desc, items, capa='queue'):
    return lib.flow(f'a18f{n}', titulo, desc, items, capa)


def comprueba():
    out = h2('comprueba', 'Cómo comprobar que funciona')
    out += h3('comprueba-pruebas', 'Las pruebas')
    out += p('Cinco pruebas son solo de hilos, sin Kafka ni base, y se explican en '
             '<a href="#hilos">La versión con hilos</a>. Las otras cinco levantan un Kafka y un PostgreSQL con '
             'Testcontainers, y prueban el recorrido completo por HTTP. Cada una usa su cliente y su período para no '
             'pisarse. Los plazos de reintento bajan a 1 y 2 segundos, y la guardia de orden va encendida.')
    out += fig(10, pasos(10, 'Qué cubren las cinco pruebas de integración', 'Repetido, envenenado, DLQ y '
                         'reinyección, orden y concurrencia sobre el mismo evento.',
                         [('dos tandas', '30 cobros, no 60'), ('veneno', 'a la DLQ'), ('banco caído', 'DLQ y reinyectar'),
                          ('precio', 'no se adelanta'), ('dos hilos', 'un solo cobro')], 'service'),
               'Una prueba por cada promesa de la guía.')
    out += archivo(TEST + 'TestcontainersConfig.java')
    out += archivo(TEST + 'CobrosTest.java')
    out += pre('./mvnw verify')
    out += p('Tiene que terminar en <code>BUILD SUCCESS</code> con 10 pruebas y ninguna falla. Con Docker apagado, '
             'las cinco de <code>CobrosTest</code> fallan al arrancar los contenedores y las de hilos pasan. Las '
             'fallas que siguen las provocas a mano, con el compose.')

    out += fallo(1, 'el mismo cobro dos veces',
                 'Pide la tanda de 2027-01 dos veces seguidas y mira el informe y el topic:'
                 + pre(POST + '\n' + POST + '\nsleep 10\ncurl -s localhost:8080/api/informe\nsource scripts/lib.sh\nkafka kafka-get-offsets.sh --topic cobros --time -1\ndocker compose logs worker | grep -c DUPLICATE'),
                 'El topic tiene 60 mensajes (suma los offsets finales de las 6 particiones), el informe tiene 30 cobros y el último comando imprime 30. Repite todo con <code>down -v</code> y <code>DEDUPE=false docker compose up -d</code>: 60 cobros y 30 duplicados.',
                 'Un cliente que reintenta o una persona que aprieta dos veces el botón son el caso normal. El productor idempotente no lo ve.',
                 'Vuelve a dejar el dedupe encendido con <code>docker compose up -d</code>.', CERO)
    out += fig(11, lanes('a18f11', 'Dos tandas en el log', 'El topic tiene dos mensajes por cliente con el mismo '
                         'eventId; la tabla charges tiene uno.',
                         [('en el log', [('tanda 1|cobro:cus-01', 'queue'), ('tanda 2|cobro:cus-01', 'queue')]),
                          ('con dedupe', [('APPLIED|1 cobro', 'dg-ok'), ('DUPLICATE|nada', 'dg-box')]),
                          ('sin dedupe', [('APPLIED|1 cobro', 'dg-ok'), ('APPLIED|otro cobro', 'dg-bad')])]),
               'El offset es distinto; el hecho es el mismo.')

    out += fallo(2, 'el worker muere entre el cobro y el offset',
                 'El worker se apaga solo después del commit del cobro de cus-07, sin confirmar:'
                 + pre('CRASH_ON=cobro:cus-07:2027-01 docker compose up -d worker\n' + POST + "\nsleep 5\ndocker compose ps -a worker\nbash scripts/grupo.sh\ndocker compose up -d worker     # sin CRASH_ON\nsleep 60\ncurl -s localhost:8080/api/informe"),
                 'El contenedor queda en <code>Exited (137)</code> y <code>grupo.sh</code> muestra lag. El worker nuevo tarda hasta 45&#8239;s en recibir esas particiones, porque el broker espera <code>session.timeout.ms</code> antes de dar por muerto al anterior. Después, su log dice <code>DUPLICATE cobro:cus-07:2027-01</code> y el informe tiene 30 cobros. Con <code>DEDUPE=false</code> en los dos arranques salen 31: el único repetido es cus-07.',
                 'Es la ventana que no se puede cerrar: entre dos sistemas no hay una transacción común. Lo que se puede es que repetir no haga daño.',
                 'Deja el worker sin <code>CRASH_ON</code>.', CERO)
    out += fig(12, seq('a18f12', 'Muerte entre el efecto y el offset', 'El worker guarda el cobro de cus-07, muere, y '
                       'el nuevo worker recibe el mismo mensaje.',
                       [('k', 'Kafka'), ('w1', 'worker 1'), ('db', 'PostgreSQL'), ('w2', 'worker 2')],
                       [('k', 'w1', 'cus-07', 'req'), ('w1', 'db', 'COMMIT', 'req'), ('cut', 'halt(137): no hay commit del offset'),
                        ('note', 'k', 'espera 45 s'), ('k', 'w2', 'cus-07 otra vez', 'async'), ('w2', 'db', 'marca: ya existe', 'req')]),
               'Los mensajes anteriores de esa partición ya estaban confirmados; solo vuelve el que quedó en el aire.')

    out += fallo(3, 'un mensaje envenenado',
                 'Primero la versión que no lo aparta. Publica el veneno en la partición de cus-05 y pide la tanda:'
                 + pre("POISON=block docker compose up -d worker\ncurl -s -X POST localhost:8080/api/veneno -H 'Content-Type: application/json' -d '{\"cliente\":\"cus-05\"}'\n" + POST + "\nsleep 10\nbash scripts/grupo.sh\ncurl -s localhost:8080/api/informe\n\ndocker compose up -d worker     # POISON=dlq, el valor por defecto\nsleep 15\ncurl -s localhost:8080/api/informe\ncurl -s localhost:8080/api/dlq"),
                 'Con <code>block</code>, el log repite el error una vez por segundo, una sola partición queda con lag y faltan los cobros de los clientes que comparten partición con cus-05. Con <code>dlq</code>, el informe llega a 30 y la DLQ muestra el mensaje con su <code>error</code> y su <code>origen</code>.',
                 'Un solo registro mal formado puede detener los cobros de una parte de los clientes mientras el resto funciona, que es difícil de ver en un promedio.',
                 'El mensaje queda en la DLQ: reinyectarlo lo devuelve ahí.', CERO)
    out += fig(13, lanes('a18f13', 'Bloquear o apartar', 'Con block la partición no pasa del veneno; con dlq lo copia y sigue.',
                         [('block', [('veneno|reintenta', 'dg-bad'), ('cus-05|espera', 'dg-warnbox'), ('otro|espera', 'dg-warnbox')]),
                          ('dlq', [('veneno|a la DLQ', 'dg-warnbox'), ('cus-05|cobrado', 'dg-ok'), ('otro|cobrado', 'dg-ok')])]),
               'El daño de un envenenado es lo que hace esperar detrás.')

    out += fallo(4, 'el banco no responde para un cliente',
                 'Haz que todos los cobros de cus-02 fallen, mira la DLQ a los 40 segundos, arregla la causa y reinyecta:'
                 + pre("curl -s -X POST localhost:8080/api/clientes/cus-02/fallas -H 'Content-Type: application/json' -d '{\"tipo\":\"cobro.pedido\",\"veces\":-1}'\n" + POST + "\nsleep 40\ncurl -s localhost:8080/api/informe\ncurl -s localhost:8080/api/dlq\ncurl -s -X POST localhost:8080/api/clientes/cus-02/fallas -H 'Content-Type: application/json' -d '{\"tipo\":\"cobro.pedido\",\"veces\":0}'\ncurl -s -X POST localhost:8080/api/dlq/reinyectar\nsleep 3\ncurl -s localhost:8080/api/informe"),
                 'El log muestra <code>reintento 2 en 5 s</code>, <code>reintento 3 en 30 s</code> y <code>a la DLQ</code>. El informe queda en 29 mientras los demás ya se cobraron. La reinyección responde <code>{"reinyectados":1}</code> y el informe llega a 30.',
                 'Los otros 29 clientes no esperaron por uno. Y el que falló no se perdió: está guardado con su motivo.',
                 'No queda nada por deshacer.', CERO)
    out += fig(14, pasos(14, 'El cobro de cus-02', 'Tres intentos, DLQ, arreglo y reinyección.',
                         [('intento 1', 'falla'), ('a los 5 s', 'falla'), ('30 s más', 'falla'), ('DLQ', 'espera a alguien'),
                          ('veces = 0', 'causa resuelta'), ('reinyectar', 'cobrado')]),
               'La reinyección va después de arreglar, no antes.')

    out += fallo(5, 'el reintento desordena',
                 'El próximo cambio de precio de cus-03 falla una vez. Después cambia el precio y pide la tanda:'
                 + pre("curl -s -X POST localhost:8080/api/clientes/cus-03/fallas -H 'Content-Type: application/json' -d '{\"tipo\":\"precio.cambiado\",\"veces\":1}'\ncurl -s -X PUT localhost:8080/api/clientes/cus-03/precio -H 'Content-Type: application/json' -d '{\"precio\":1990}'\n" + POST + "\nsleep 12\ncurl -s localhost:8080/api/clientes/cus-03"),
                 'El cliente queda con <code>price_cents</code> 1990 y un cobro de <strong>990</strong>: se cobró el precio viejo. Repite desde cero con <code>ORDER_GUARD=true docker compose up -d</code>: el cobro es de 1990 y el log muestra que el cobro también pasó por el reintento.',
                 'No hay excepción, ni mensaje en la DLQ, ni alerta. Es un dato incorrecto que se descubre cuando un cliente reclama.',
                 'Apaga la guardia si quieres seguir con el valor por defecto.', CERO)
    out += fig(15, lanes('a18f15', 'El orden en que se aplican', 'Sin guardia el cobro se aplica antes que el precio; con guardia, después.',
                         [('sin guardia', [('1. cobro v2|990', 'dg-bad'), ('2. precio v1|1990', 'dg-box')]),
                          ('con guardia', [('1. precio v1|1990', 'dg-ok'), ('2. cobro v2|1990', 'dg-ok')])]),
               'La versión convierte un error callado en un reintento.')

    out += fallo(6, 'un rebalanceo a mitad de un cobro',
                 'Dos workers, un evento que tarda 15&#8239;s y un <code>max.poll.interval.ms</code> de 10&#8239;s:'
                 + pre("PROCESS_MS=15000 MAX_POLL_INTERVAL_MS=10000 docker compose up -d --scale worker=2\nsleep 10\ncurl -s -X PUT localhost:8080/api/clientes/cus-09/precio -H 'Content-Type: application/json' -d '{\"precio\":1290}'\nsleep 30\ndocker compose logs worker\nbash scripts/grupo.sh"),
                 'El worker que tomó el mensaje avisa que superó <code>max.poll.interval.ms</code> y deja el grupo. El otro recibe la partición y el mismo mensaje, espera en la marca de procesado a que el primero confirme y lo registra como <code>DUPLICATE</code>. El primero puede mostrar un <code>CommitFailedException</code> al querer confirmar. El precio se aplicó una vez.',
                 'Que un consumidor deje de ser dueño no detiene su código. Dos procesos tienen el mismo mensaje en la mano y solo la base lo ordena.',
                 'Vuelve a los valores por defecto con <code>docker compose up -d --scale worker=1</code>.', CERO)
    out += fig(16, seq('a18f16', 'Dos dueños del mismo mensaje', 'El primer worker pasa el plazo, el segundo recibe la '
                       'partición y espera en la marca.',
                       [('w1', 'worker 1'), ('db', 'PostgreSQL'), ('k', 'Kafka'), ('w2', 'worker 2')],
                       [('k', 'w1', 'precio de cus-09', 'req'), ('w1', 'db', 'marca (15 s)', 'req'),
                        ('note', 'k', '10 s sin poll'), ('k', 'w2', 'mismo mensaje', 'async'),
                        ('w2', 'db', 'marca: espera', 'req'), ('w1', 'db', 'COMMIT', 'req'), ('db', 'w2', '0 filas', 'res'),
                        ('w1', 'k', 'commit rechazado', 'fail')]),
               'El arreglo no es subir el plazo sin límite: es que cada lote termine a tiempo, con menos registros por <code>poll</code>.')

    out += fallo(7, 'el lag crece y los workers de sobra',
                 'Cada cobro tarda 1&#8239;s. Pide la tanda, mira el lag y después escala, repitiendo la variable:'
                 + pre("PROCESS_MS=1000 docker compose up -d\n" + POST + "\nbash scripts/grupo.sh\nPROCESS_MS=1000 docker compose up -d --scale worker=3\nbash scripts/grupo.sh\nPROCESS_MS=1000 docker compose up -d --scale worker=8\nsource scripts/lib.sh\nkafka kafka-consumer-groups.sh --describe --group cobranza --members"),
                 'Con un worker, los 30 cobros tardan al menos 30&#8239;s (30 × 1&#8239;s, uno por vez). Con tres tardan al menos 10&#8239;s, y más si una partición juntó más clientes. Con ocho, dos miembros aparecen con 0 particiones. El log de los workers muestra qué particiones se quitan y se asignan en cada cambio.',
                 'Escalar consumidores tiene un techo que se decidió al crear el topic.',
                 'Vuelve a <code>docker compose up -d --scale worker=1</code>.', CERO)
    out += fig(17, lanes('a18f17', 'Seis particiones y ocho workers', 'Seis workers tienen una partición cada uno y dos no tienen ninguna.',
                         [('particiones', [(f'p{i}', 'queue') for i in range(6)]),
                          ('workers 1 a 6', [(f'w{i + 1}', 'dg-ok') for i in range(6)]),
                          ('workers 7 y 8', [('w7 ocioso', 'dg-warnbox'), ('w8 ocioso', 'dg-warnbox')])]),
               'El paralelismo útil de un grupo es el número de particiones.')

    out += fallo(8, 'volver a leer el log',
                 'Con la tanda ya cobrada, reconstruye los reportes y después haz retroceder a la cobranza:'
                 + pre("bash scripts/reprocesar.sh\nsleep 10\ncurl -s localhost:8080/api/informe\n\nsource scripts/lib.sh\ndocker compose stop worker\nkafka kafka-consumer-groups.sh --group cobranza --topic cobros --reset-offsets --to-earliest --execute\ndocker compose start worker\nsleep 10\ncurl -s localhost:8080/api/informe\ndocker compose logs worker | grep -c DUPLICATE"),
                 'Los reportes vuelven a 30 eventos de 2027-01 desde una tabla vacía. Al retroceder la cobranza, todos los mensajes llegan otra vez, se cuentan como <code>DUPLICATE</code> y los cobros siguen en 30. Con <code>--to-datetime 2027-01-01T00:00:00.000</code> se retrocede a un momento en lugar de al principio.',
                 'Reprocesar es la razón para usar un log. Solo es seguro si cada consumidor aguanta repetidos.',
                 'No queda nada por deshacer.', 'Pide la tanda una vez sobre una base limpia: ' + pre('docker compose down -v && docker compose up -d\n' + POST))
    out += fig(18, pasos(18, 'Reconstruir una proyección', 'Detener, mover el offset, borrar tabla y marcas, arrancar.',
                         [('detener', 'sin miembros'), ('offset a 0', 'reset-offsets'), ('borrar', 'tabla y marcas'), ('arrancar', 'lee todo')], 'service'),
               'Las marcas se borran junto con la tabla: si quedan, el grupo cree que ya contó todo.')

    out += fallo(9, 'la retención borra lo que no se leyó',
                 'En un topic aparte con 10&#8239;s de retención:' + pre('bash scripts/retencion.sh'),
                 'Antes, el offset más viejo es 0 y el final 100. Después, el más viejo ya no es 0: los primeros mensajes se borraron sin que ningún grupo los leyera.',
                 'Un grupo atrasado más que la retención pierde datos sin ningún error: su posición deja de existir y sigue desde donde diga <code>auto.offset.reset</code>. Por eso se alerta por lag en tiempo y no solo en cantidad.',
                 'El topic <code>retencion</code> no molesta a los demás.')
    out += fig(19, lanes('a18f19', 'Retención', 'Los segmentos viejos se borran y el principio del log avanza.',
                         [('antes', [('segmento 1|0 a 99', 'queue'), ('activo|100…', 'queue')]),
                          ('después', [('borrado', 'dg-bad'), ('activo|100…', 'queue')])]),
               'Kafka borra segmentos enteros, nunca el segmento activo.')
    return out


def hilos():
    out = h2('hilos', 'La versión con hilos')
    out += p('En la versión tradicional, cada worker procesa un mensaje por vez: si cada cobro espera 1&#8239;s al '
             'banco, 30 cobros tardan 30&#8239;s aunque la CPU no haga nada. Se puede escalar el grupo hasta 6 '
             'workers. Más allá, o dentro de cada uno, hace falta paralelismo en la partición, y ahí se rompen dos '
             'cosas: el orden por cliente y el significado del offset.')
    out += fig(20, lanes('a18f20', 'Carriles por cliente dentro de un lote', 'Un lote de seis mensajes de tres clientes '
                         'se reparte en tres carriles. Cada carril va en orden; los carriles van a la vez; el offset se '
                         'confirma al final.',
                         [('carril cus-03', [('1. precio v1', 'service'), ('2. cobro v2', 'service')]),
                          ('carril cus-07', [('1. cobro v1', 'service')]),
                          ('carril cus-02', [('1. cobro v1', 'service'), ('2. precio v2', 'service'), ('3. cobro v3', 'service')]),
                          ('al final', [('commit del lote', 'dg-ok')])]),
               'El carril conserva el orden; el commit al final conserva el offset.')
    out += p('Confirmar un offset dice "todo lo anterior está hecho". Si el hilo del offset 9 termina antes que el '
             'del 5 y confirmas el 10, una caída pierde el 5. La salida simple es esperar a todos y confirmar el '
             'lote. El precio: el carril más lento retiene a los demás, y una caída repite hasta un lote entero en '
             'lugar de un mensaje. La tabla de procesados absorbe esa repetición.')
    out += archivo(JAVA + 'worker/KeyedExecutor.java')
    out += p('Un <code>Semaphore</code> pone el tope: hilos virtuales hay de sobra, conexiones a la base no. El '
             '<code>get()</code> de cada carril se espera aunque otro haya fallado, para que ningún hilo siga '
             'escribiendo cuando el lote ya se está reintentando.')
    out += archivo(JAVA + 'worker/ParallelListener.java')
    out += h3('hilos-fallas', 'Las fallas de concurrencia, en JUnit')
    out += table(['Falla', 'Cómo se fuerza', 'Prueba'], [
        ['Un hilo por mensaje desordena', '<code>CountDownLatch</code>: el primero espera al segundo.', '<code>unHiloPorMensajeRompeElOrden</code>'],
        ['Los carriles conservan el orden', '200 mensajes de 5 clientes.', '<code>conCarrilesElOrdenDeCadaClaveSeConserva</code>'],
        ['Claves distintas van de verdad a la vez', '<code>CyclicBarrier</code> de 2: si no coinciden, vence.', '<code>clavesDistintasCorrenALaVez</code>'],
        ['Más tareas que conexiones', 'Contador con máximo, tope 4.', '<code>nuncaHayMasTareasQueElTope</code>'],
        ['Un carril falla y se confirma igual', 'El primero de la clave <code>a</code> lanza.', '<code>siUnCarrilFallaLosDemasTerminanYSeAvisa</code>'],
        ['Dos procesos con el mismo evento', 'Dos hilos y un latch contra PostgreSQL.', '<code>elMismoEventoEnDosHilosALaVezSeAplicaUnaVez</code>'],
    ])
    out += fig(21, seq('a18f21', 'Un hilo por mensaje', 'El cobro termina antes que el cambio de precio del mismo cliente.',
                       [('l', 'listener'), ('h1', 'hilo 1'), ('h2', 'hilo 2')],
                       [('l', 'h1', 'precio v1', 'req'), ('l', 'h2', 'cobro v2', 'req'), ('h2', 'l', 'cobró 990', 'fail'),
                        ('h1', 'l', 'precio 1990', 'res')]),
               'La primera prueba fuerza este orden con un latch: sin él, pasaría algunas veces y otras no.')
    out += archivo(TEST + 'KeyedExecutorTest.java')
    out += p('Ahora con el compose. Cuenta antes de correr: 30 cobros de 1&#8239;s, de a 8 a la vez, no pueden bajar '
             'de 4&#8239;s (30 entre 8, hacia arriba), y con lotes de hasta 10 mensajes serán algo más.')
    out += pre('docker compose down -v\nPARALLEL=true PROCESS_MS=1000 docker compose up -d\n' + POST + '\nbash scripts/grupo.sh')
    out += p('El lag tiene que llegar a 0 mucho antes que los 30&#8239;s de la versión secuencial. Anota tu tiempo. '
             'Si subes <code>MAX_POLL_RECORDS</code>, el lote tiene que seguir terminando dentro de '
             '<code>max.poll.interval.ms</code>.')
    out += table(['', 'Secuencial', 'Con carriles'], [
        ['Mensajes a la vez por worker', '1', 'hasta <code>CONCURRENCY</code> (8)'],
        ['Orden por cliente', 'el de la partición', 'el de la partición, por carril'],
        ['Cuándo confirma', 'después de cada mensaje', 'después del lote'],
        ['Repetidos tras una caída', 'como mucho 1 por worker', 'hasta un lote (<code>MAX_POLL_RECORDS</code>)'],
        ['Conexiones a la base', '1 por listener', 'hasta 8, de un pool de 10'],
    ])
    return out


def cierre():
    out = lib.repo_box('a18', 'Marca lo que comprobaste:', [
        ('verify', 'Las diez pruebas pasan con <code>./mvnw verify</code>.'),
        ('doble', 'Con dos tandas contaste 30 cobros con dedupe y 60 sin él.'),
        ('caida', 'Mataste al worker entre el cobro y el offset y encontraste el único repetido.'),
        ('veneno', 'Un mensaje envenenado detuvo una partición, y con la DLQ dejó de hacerlo.'),
        ('dlq', 'Mandaste un cobro a la DLQ, arreglaste la causa y lo reinyectaste.'),
        ('orden', 'Viste el cobro con el precio viejo y lo evitaste con la guardia de versiones.'),
        ('rebalanceo', 'Provocaste un rebalanceo a mitad de un cobro y se aplicó una sola vez.'),
        ('lag', 'Mediste el lag con 1 y 3 workers y viste dos workers sin partición.'),
        ('reproceso', 'Volviste atrás un grupo, y la retención te borró mensajes en el topic de prueba.'),
        ('hilos', 'Comparaste el tiempo de la tanda secuencial con el de los carriles.'),
    ])
    out += lib.connect([
        ('<a href="a09-colas.html">A09. Colas y pub/sub</a>', 'Reemplaza el relay de A09 para que publique su <a href="../glosario.html#t-outbox">outbox</a> en un topic en lugar de un stream de Redis: desaparece el hueco del paso 2 entre el número y el envío. Los conceptos son los de <a href="../modules/m07-mensajeria.html#outbox">M07</a>.'),
        ('<a href="a15-pagos.html">A15. Idempotencia de punta a punta</a>', 'Cambia el cobro simulado por la pasarela en modo de prueba, con el <code>eventId</code> como <code>Idempotency-Key</code>: es la marca que la base no puede poner. Ver <a href="../glosario.html#t-idempotencia">idempotencia</a>.'),
        ('<a href="a14-observabilidad.html">A14. Observabilidad</a>', 'Lleva el lag de cada grupo y la cantidad de mensajes en la DLQ a Prometheus, y alerta por los dos (<a href="../modules/m07-mensajeria.html#fallos">M07</a>).'),
    ])
    return out


def build():
    return (h2('decisiones', 'Decisiones guiadas') + p('Ocho decisiones sobre este mismo sistema. Respóndelas antes de provocar las fallas.')
            + '<div data-exercise="a18-kafka"></div>\n' + comprueba() + hilos() + cierre())
