# A18, parte 1: objetivos, la excusa, endpoints, dependencias e infraestructura.
from a18_comun import *  # noqa: F401,F403


def arq():
    f = 'a18f1'
    b = [
        box(20, 20, 110, 56, 'curl', 'tu terminal', 'client', part='curl'),
        box(190, 20, 130, 56, 'api', 'publica', 'service', part='api'),
        box(400, 14, 170, 68, 'topic cobros', '6 particiones', 'queue', part='cobros'),
        box(630, 20, 120, 56, 'reports', 'grupo reportes', 'service', part='reports'),
        box(400, 140, 170, 56, 'worker', 'grupo cobranza', 'service', part='worker'),
        box(630, 140, 120, 56, 'reintentos', '.1 y .2', 'queue', part='retry'),
        box(630, 236, 120, 56, 'cobros.dlq', '1 partición', 'queue', part='dlq'),
        box(190, 236, 130, 56, 'PgBouncer', 'transaction', 'queue', part='pgb'),
        box(20, 236, 110, 56, 'PostgreSQL', '18', 'db', part='pg'),
        edge(f, 'M132 48 H186', label='HTTP', lx=159, ly=40),
        edge(f, 'M322 48 H396', label='produce', lx=359, ly=40),
        edge(f, 'M572 48 H626', label='lee', lx=599, ly=40),
        edge(f, 'M485 84 V136', label='poll y commit del offset', lx=495, ly=114, anchor='start'),
        edge(f, 'M572 156 H626', label='falló', lx=599, ly=148),
        edge(f, 'M628 182 H574', dashed=True, label='vuelve', lx=600, ly=198),
        edge(f, 'M690 198 V232', label='3 fallas', lx=700, ly=220, anchor='start'),
        edge(f, 'M410 198 V264 H324', label='marca y cobro', lx=420, ly=256, anchor='start'),
        edge(f, 'M188 264 H134'),
        edge(f, 'M255 78 V232', label='números de versión', lx=247, ly=160, anchor='end'),
    ]
    return svg(f, 770, 310, 'Los cobros mensuales sobre un log',
               'curl pide una tanda de cobros a la api. La api numera cada evento en PostgreSQL y lo publica en el '
               'topic cobros, de 6 particiones, con el id del cliente como clave. El grupo cobranza, los workers, lee '
               'el topic, guarda la marca de procesado y el cobro en una transacción y confirma el offset. Lo que '
               'falla pasa a dos topics de reintento y, a la tercera, a cobros.dlq. El grupo reportes lee el mismo '
               'topic por separado.', '\n'.join(b))


def particiones():
    return lanes('a18f2', 'La clave decide la partición',
                 'Tres particiones del topic. Los eventos de cus-03 caen siempre en la partición 0, en el orden en '
                 'que se publicaron; los de cus-07 en la 1. Entre particiones no hay orden.',
                 [('partición 0', [('cus-03|precio v1', 'queue'), ('cus-03|cobro v2', 'queue'), ('cus-11|cobro v1', 'queue')]),
                  ('partición 1', [('cus-07|cobro v1', 'queue'), ('cus-01|cobro v1', 'queue')]),
                  ('partición 2', [('cus-02|cobro v1', 'queue'), ('cus-09|precio v1', 'queue'), ('cus-09|cobro v2', 'queue'), ('cus-05|cobro v1', 'queue')])])


def build():
    out = lib.objectives([
        'Decidir la clave de un mensaje sabiendo qué orden te da y qué techo de paralelismo te pone.',
        'Leer el lag de un grupo, provocar un rebalanceo a mitad de un cobro y volver a leer un topic desde un offset anterior.',
        'Decir qué evita el productor idempotente y qué no, y cerrar lo que falta con una tabla de procesados en la transacción del efecto.',
        'Reintentar en topics aparte sin desordenar los hechos de un cliente, apartar a una DLQ lo que no se puede procesar y reinyectarlo.',
        'Procesar una partición con varios hilos sin perder el orden por clave ni confirmar un offset de más.',
    ])

    out += h2('excusa', 'La excusa')
    out += p('Un servicio de suscripción tiene 30 clientes y cobra una vez al mes. Alguien pide la tanda de cobros y '
             'el sistema tiene que cobrar a cada uno exactamente una vez, al precio que tenía cuando se pidió. Entre '
             'el pedido y el cobro hay un log: <dfn data-term="log-distribuido">Kafka</dfn>. El log guarda cada hecho '
             'en orden dentro de su partición, lo conserva aunque ya se haya leído y deja que varios grupos lo lean '
             'a su ritmo.')
    out += p('Lo que no hace es cobrar una sola vez por ti. Un proceso puede morir entre el cobro y la confirmación, '
             'un mensaje puede publicarse dos veces, un banco puede no contestar y un mensaje puede llegar roto. '
             'Vas a provocar cada una de esas cosas. El cobro es simulado: es una fila en una tabla, sin ninguna '
             'pasarela de pagos. La diferencia importa y se ve en el paso 3.')
    out += fig(1, arq(), 'La api publica en <code>cobros</code> con el id del cliente como clave. El grupo '
               '<code>cobranza</code> cobra y confirma su offset; el grupo <code>reportes</code> lee lo mismo por su '
               'cuenta. Lo que falla sale del topic principal hacia los de reintento y, si no hay caso, a la DLQ.', True)

    out += h2('endpoints', 'Los endpoints')
    out += table(['Método y ruta', 'Qué hace', 'Respuesta'], [
        ['<span class="ep-method" data-m="POST">POST</span> <code>/api/cobros</code>', 'Publica un cobro por cliente para un período.', '202, 400'],
        ['<span class="ep-method" data-m="PUT">PUT</span> <code>/api/clientes/{id}/precio</code>', 'Publica un cambio de precio.', '202, 400, 404'],
        ['<span class="ep-method" data-m="GET">GET</span> <code>/api/clientes/{id}</code>', 'Precio, versiones y cobros de un cliente.', '200, 404'],
        ['<span class="ep-method" data-m="GET">GET</span> <code>/api/informe</code>', 'Cobros, duplicados, centavos y la tabla de reportes.', '200'],
        ['<span class="ep-method" data-m="POST">POST</span> <code>/api/clientes/{id}/fallas</code>', 'Hace fallar los próximos N eventos de un cliente.', '204, 400'],
        ['<span class="ep-method" data-m="POST">POST</span> <code>/api/veneno</code>', 'Publica un mensaje que no es JSON.', '202'],
        ['<span class="ep-method" data-m="GET">GET</span> <code>/api/dlq</code>', 'Lo que está en la DLQ sin reinyectar.', '200'],
        ['<span class="ep-method" data-m="POST">POST</span> <code>/api/dlq/reinyectar</code>', 'Lo devuelve al topic principal.', '200'],
    ])
    out += ('<div class="endpoint">\n<div class="ep-head"><span class="ep-method" data-m="POST">POST</span>'
            '<code class="ep-path">/api/cobros</code></div>\n'
            '<p class="ep-desc">Numera y publica un evento <code>cobro.pedido</code> por cliente, y espera la '
            'confirmación de Kafka de cada uno. Pedir el mismo período otra vez publica los mismos eventos otra vez.</p>\n'
            '<div class="ep-body">\n<p class="ep-sec">Request</p>\n'
            + code('http', 'POST /api/cobros HTTP/1.1\nHost: localhost:8080\nContent-Type: application/json\n\n{"periodo": "2027-01"}')
            + '<p class="ep-sec">Respuesta 202</p>\n' + code('json', '{"publicados": 30}')
            + '<p class="ep-sec">Lo que viaja por el topic, con clave <code>cus-01</code></p>\n'
            + code('json', '{"eventId": "cobro:cus-01:2027-01", "type": "cobro.pedido", "customerId": "cus-01",\n "version": 1, "period": "2027-01", "priceCents": null}')
            + '</div>\n</div>\n')

    out += h2('dependencias', 'Dependencias')
    out += table(['Dependencia', 'Para qué'], [
        ['<code>spring-boot-starter-kafka</code>', 'Spring for Apache Kafka 4.2.1 y el cliente 4.4.0: <code>KafkaTemplate</code>, <code>@KafkaListener</code>, confirmación manual y creación de topics.'],
        ['<code>spring-boot-starter-webmvc</code>', 'La api y el JSON (Jackson 3).'],
        ['<code>spring-boot-starter-actuator</code>', '<code>/actuator/health</code>, que usan los healthcheck del compose.'],
        ['<code>spring-boot-starter-jdbc</code>, <code>spring-boot-starter-flyway</code>, <code>flyway-database-postgresql</code>, <code>postgresql</code>', '<code>JdbcClient</code>, <code>TransactionTemplate</code> y la migración.'],
        ['<code>spring-boot-starter-webmvc-test</code>, <code>spring-boot-starter-kafka-test</code>, <code>spring-boot-testcontainers</code>, <code>testcontainers-postgresql</code>, <code>testcontainers-kafka</code> (test)', 'Diez pruebas: cinco solo de hilos y cinco contra un Kafka 4.4.0 y un PostgreSQL 18 de verdad.'],
    ])
    out += p('Versiones verificadas el 28 de diciembre de 2026 en Maven Central y Docker Hub <span class="badge badge--doc">Documentado</span>: '
             'Spring Boot 4.2.1, imagen <code>apache/kafka:4.4.0</code>, <code>postgres:18.7-alpine</code>, '
             '<code>edoburu/pgbouncer:v1.26.2-p0</code>, Java 25.')
    out += ('<details class="solution" data-toc="skip">\n<summary>Ver el pom.xml completo</summary>\n<div class="solution-body">\n'
            + archivo('pom.xml', 'xml') + '</div>\n</details>\n')

    out += h2('infraestructura', 'La infraestructura')
    out += p('Todo corre en Docker Compose: necesitas Java 25, Maven y Docker. Crea el proyecto con Spring '
             'Initializr y reemplaza el pom por el de arriba. Los scripts son de bash: en Windows, córrelos en Git '
             'Bash. Los puertos publicados (8080, 9092, 5436 y 6435) escuchan solo en <code>127.0.0.1</code>.')
    out += code('bash', '''a18-cobros/
├── pom.xml, compose.yaml, Dockerfile, .gitignore, .gitattributes
├── src/main/java/lab/cobros/   CobrosApplication, CobrosProps, Topics, Event, EventCodec, Publisher
│   ├── api/                    BillingController, EventIssuer, DlqService, UnknownCustomerException
│   ├── worker/                 RecordHandler, Processor, Router, SequentialListener, RetryListeners,
│   │                           ParallelListener, KeyedExecutor, ErrorHandlingConfig, OutOfOrderException
│   └── reports/                ReportsListener
├── src/main/resources/         application.yaml, db/migration/V1__cobros.sql
├── src/test/java/lab/cobros/   CobrosTest, KeyedExecutorTest, TestcontainersConfig
└── scripts/                    lib.sh, grupo.sh, ver.sh, reprocesar.sh, retencion.sh''')
    out += p('Kafka corre en modo <strong>KRaft</strong>: el mismo nodo es broker (guarda los mensajes) y '
             'controlador (guarda los metadatos con Raft), sin ZooKeeper, que Kafka 4 ya no admite '
             '<span class="badge badge--doc">Documentado</span>. Un solo broker no replica nada: en producción el '
             'topic lleva tres réplicas y <code>min.insync.replicas=2</code>, como cuenta '
             '<a href="../modules/m07-mensajeria.html#kafka">M07</a>.')
    out += p('El broker no tiene volumen: <code>docker compose down</code> borra los topics y los offsets. Para '
             'empezar de cero usa siempre <code>docker compose down -v</code>, que borra también la base; si borras '
             'solo una de las dos, la base recuerda eventos que Kafka ya no tiene.')
    out += archivo('compose.yaml', 'yaml')
    out += archivo('Dockerfile', 'dockerfile')
    out += archivo('.gitignore', 'bash')
    out += archivo('.gitattributes', 'bash')
    return out
