"""Genera proyectos/c1-pagos.html. Uso: python borradores/g/c1.py (solo para crearla)."""
import html
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import c1fig as F  # noqa: E402

ROOT = F.ROOT
SRC = ROOT / "borradores" / "c1src"
USED = []
J = "src/main/java/lab/pasarela/"
T = "src/test/java/lab/pasarela/"


def pre(path, source=None):
    """El archivo completo, idéntico a su fuente. source: otra ruta dentro de c1src con ese contenido."""
    real = source or path
    USED.append(real)
    name = path.split("/")[-1]
    lang = {"java": "java", "xml": "xml", "yaml": "yaml", "sql": "sql", "sh": "bash"}.get(name.split(".")[-1], "bash")
    if name == "Dockerfile":
        lang = "dockerfile"
    code = (SRC / real).read_text(encoding="utf-8").rstrip("\n")
    return f'<pre data-lang="{lang}" data-file="{path}"><code>{html.escape(code, quote=False)}</code></pre>\n'


def files(*paths):
    return "".join(pre(p) for p in paths)


def java(*names):
    return files(*(J + n for n in names))


def step(sid, title, intro, decision, discard, fail):
    return (f'<h3 id="{sid}">{title}</h3>\n{intro}\n'
            f'<aside class="callout callout--def"><p class="callout-label">La decisión</p><p>{decision}</p></aside>\n'
            f'<aside class="callout callout--tradeoff"><p class="callout-label">Lo que descartas</p><p>{discard}</p></aside>\n'
            f'<aside class="callout callout--fail"><p class="callout-label">Qué puede salir mal</p><p>{fail}</p></aside>\n')


def shell(code):
    return f'<pre data-lang="bash"><code>{html.escape(code, quote=False)}</code></pre>\n'


def endpoint(method, path, desc, request, response, codes):
    lis = "".join(f'<li><span class="st st--{c // 100}xx">{c}</span><span>{t}</span></li>' for c, t in codes)
    req = (f'<p class="ep-sec">Request</p>\n<pre data-lang="http"><code>{html.escape(request, quote=False)}</code></pre>\n'
           if request else "")
    res = (f'<p class="ep-sec">Respuesta</p>\n<pre data-lang="json"><code>{html.escape(response, quote=False)}</code></pre>\n'
           if response else "")
    return (f'<div class="endpoint">\n<div class="ep-head"><span class="ep-method" data-m="{method}">{method}</span>'
            f'<code class="ep-path">{path}</code></div>\n<p class="ep-desc">{desc}</p>\n<div class="ep-body">\n'
            f'{req}{res}<p class="ep-sec">Códigos de respuesta</p>\n<ul class="ep-responses">{lis}</ul>\n</div>\n</div>\n')


DOC = '<span class="badge badge--doc">Documentado</span>'
REF = '<span class="badge badge--ref">Diseño de referencia</span>'

PAYMENT = '''{
  "id": "019a…",
  "order_ref": "pedido-2500",
  "amount": 2500,
  "currency": "usd",
  "status": "succeeded",
  "failure_code": null
}'''


def build_body():
    b = []
    w = b.append
    w('''<section class="objectives" data-toc="skip" aria-labelledby="obj">
<h2 class="plain" id="obj">Al terminar podrás</h2>
<ul>
<li>Modelar un pago como una máquina de estados que PostgreSQL hace cumplir, incluido el estado "no sé qué pasó".</li>
<li>Llevar un ledger de doble entrada donde un asiento descuadrado no puede llegar al <code>COMMIT</code> y nada se edita.</li>
<li>Cobrar una sola vez aunque la request llegue dos veces o la respuesta de Stripe se pierda.</li>
<li>Avisar a un comercio con webhooks firmados con HMAC, con reintentos, y verificarlos del otro lado.</li>
<li>Conciliar un día contra el proveedor, primero en serie y después con hilos virtuales.</li>
<li>Leer de una réplica sin perder "leo lo que escribí".</li>
</ul>
</section>

<h2 id="excusa">La excusa</h2>
<p>Una pasarela de pagos en chico. Dos tiendas te mandan cobros por una API; tú se los pides a Stripe, anotas cuánto le debes a cada una, les avisas del resultado y cada noche compruebas que tus números coinciden con los del proveedor. Todo en modo de prueba: no se mueve dinero.</p>
<p>Lo difícil no es llamar a Stripe. Es que entre la tienda, tu base y Stripe no hay una transacción que los una, así que en cualquier punto puedes quedarte a medias:</p>
<ul>
<li><b>El pago duplicado.</b> La tienda manda dos veces el mismo cobro.</li>
<li><b>El resultado desconocido.</b> Pediste el cobro y la respuesta no llegó. No sabes si el cliente pagó.</li>
<li><b>La réplica atrasada.</b> La tienda crea un pago, lo consulta enseguida y le dices que no existe.</li>
<li><b>El asiento descuadrado.</b> Un bug anota un centavo de menos y nadie lo ve hasta fin de mes.</li>
</ul>
''')
    w(F.fig_arq())
    w('''<div class="table-wrap"><table class="t">
<thead><tr><th>De → a</th><th>Protocolo y formato</th><th>Con qué permiso</th></tr></thead>
<tbody>
<tr><td>Comercio → api</td><td>HTTP, JSON, <code>Idempotency-Key</code></td><td>Clave de API del comercio (en la base, su SHA-256)</td></tr>
<tr><td>api y worker → Stripe</td><td>HTTPS, SDK de Java</td><td>Una clave de prueba <code>rk_test_</code></td></tr>
<tr><td>Stripe → api</td><td>Webhook firmado</td><td>El <code>whsec_</code> verifica la firma</td></tr>
<tr><td>worker → tienda</td><td>HTTP, JSON firmado con HMAC</td><td>El secreto de ese comercio</td></tr>
<tr><td>api → primario y réplica</td><td>SQL</td><td>Rol <code>pasarela_api</code>: sin <code>DELETE</code></td></tr>
<tr><td>worker → primario</td><td>SQL</td><td>Rol <code>pasarela_worker</code>: sin <code>DELETE</code></td></tr>
<tr><td>tienda → primario</td><td>SQL</td><td>Rol <code>pasarela_tienda</code>: su inbox y los secretos</td></tr>
</tbody></table></div>
<p>De tu máquina solo salen las llamadas a Stripe. Ninguna tarjeta pasa por aquí: el comercio manda un token <code>pm_…</code>, que en una tienda real crea Stripe en el navegador y en este laboratorio es uno de los tokens de prueba.</p>

<h2 id="endpoints">Los endpoints</h2>
''')
    w(endpoint("POST", "/v1/payments", "Cobra. La tienda lo llama una vez por intento de compra y repite la misma clave si no tuvo respuesta.",
               '''POST /v1/payments
Authorization: Bearer tk_demo_norte
Idempotency-Key: 6f1c0a3e-9a5b-4a0f-8d55-1d0f5b7c9e21
Content-Type: application/json

{"order_ref":"pedido-2500","amount":2500,"currency":"usd","payment_method":"pm_card_visa"}''', PAYMENT,
               [(201, "Resultado definitivo: <code>succeeded</code> o <code>failed</code>. Un rechazo de tarjeta también es 201."),
                (202, "<code>unknown</code> o <code>pending</code>: todavía no se sabe. Repite con la misma clave."),
                (400, "Body inválido o falta la clave."), (401, "Clave de API desconocida."),
                (409, "Otra request con esta clave está en curso."), (422, "La misma clave con otro body."),
                (502, "Problema entre la pasarela y Stripe."), (503, "Stripe pide esperar.")]))
    w(endpoint("GET", "/v1/payments/{id}", "Consulta un pago propio. Con <code>Pasarela-Min-LSN</code> garantiza que ves tu escritura.",
               '''GET /v1/payments/019a…
Authorization: Bearer tk_demo_norte
Pasarela-Min-LSN: 0/1A2B3C4''', PAYMENT,
               [(200, "El header <code>Pasarela-Read-From</code> dice <code>replica</code> o <code>primary</code>."),
                (404, "No existe o es de otro comercio: no se distingue.")]))
    w(endpoint("POST", "/v1/payments/{id}/refund", "Reembolsa el total. Repetirlo devuelve lo mismo.", "", PAYMENT.replace("succeeded", "refunded"),
               [(200, "Quedó <code>refunded</code>."), (202, "Stripe aceptó y aún no lo confirma."),
                (404, "No existe o no es tuyo."), (409, "No está aprobado.")]))
    w(endpoint("GET", "/v1/balance", "Cuánto le debe la pasarela al comercio, sumado desde el ledger.", "",
               '{"amount": 2412, "currency": "usd"}', [(200, "En centavos."), (401, "Sin clave.")]))
    w(endpoint("POST", "/webhooks/stripe", "Lo llama Stripe.", "", "",
               [(200, "Guardado (o ya estaba, o no interesa)."), (400, "Firma inválida o vieja.")]))
    w(endpoint("POST", "/admin/conciliacion?day=AAAA-MM-DD", "En el worker (puerto 8081). Header <code>Admin-Token</code>.", "", "",
               [(200, "El informe de la corrida."), (401, "Token equivocado."), (409, "Ya hay una corrida abierta para ese día.")]))
    w(endpoint("POST", "/webhooks/pasarela/{comercio}", "En la tienda de ejemplo (puerto 8090). Lo llama el worker.", "", "",
               [(200, "Recibido, aunque sea repetido."), (401, "Firma inválida."), (500, "Con <code>TIENDA_FAIL=true</code>.")]))

    w('''<h2 id="dependencias">Dependencias</h2>
<div class="table-wrap"><table class="t">
<thead><tr><th>Pieza</th><th>Versión</th><th>Para qué</th></tr></thead>
<tbody>
<tr><td>Java</td><td>25</td><td>Hilos virtuales, records, <code>switch</code> con patrones</td></tr>
<tr><td>Spring Boot</td><td>4.1.4</td><td>Web, JDBC, Flyway, actuator. Existe la línea 4.2; aquí se usa la 4.1</td></tr>
<tr><td>stripe-java</td><td>34.2.0</td><td>El SDK de Stripe. Existe la 35.0.0, una versión mayor que esta guía no usa</td></tr>
<tr><td>PostgreSQL</td><td>18.7</td><td><code>uuidv7()</code>, triggers diferidos, streaming replication</td></tr>
<tr><td>eclipse-temurin</td><td>25.0.5_8-jre-noble</td><td>La imagen donde corre el jar</td></tr>
</tbody></table></div>
<p>Las versiones se consultaron en Maven Central y Docker Hub el 2026-12-28. No hay Spring Security: la única autenticación es una clave por comercio, en un filtro corto. Tampoco JPA: aquí el SQL exacto es el diseño.</p>
''')
    w(pre("pom.xml"))

    w('''<h2 id="infraestructura">La infraestructura</h2>
<p>Un primario, una réplica que lo sigue y una sola imagen que hace cuatro papeles según el perfil de Spring. Copia <code>.env.example</code> como <code>.env</code> antes de levantar nada.</p>
''')
    w(files("compose.yaml", ".env.example", "Dockerfile", ".gitignore", ".gitattributes"))
    w('''<p>El arranque de la aplicación: la clase principal, sus propiedades y el papel <code>migrate</code>, que crea las tablas y sale.</p>''')
    w(files("src/main/resources/application.yaml"))
    w(java("PasarelaApplication.java", "PasarelaProps.java", "OneShot.java"))

    w('<h2 id="paso-a-paso">Paso a paso</h2>\n<p>Los archivos Java van en la ruta que muestra cada bloque. El proyecto compila cuando están todos: hasta el paso 10 no intentes construirlo.</p>\n')

    w(step("paso-stripe", "Paso 1. Stripe, solo en modo de prueba",
           f'''<ol class="steps">
<li><span class="step-title">Cuenta</span>Crea una cuenta en Stripe y quédate en el entorno de pruebas (sandbox). No hace falta activar cobros reales.</li>
<li><span class="step-title">Clave restringida</span>Crea una clave <code>rk_test_</code> con permiso de escritura en <em>PaymentIntents</em> y <em>Refunds</em>, y lectura en <em>Charges</em>. Nada más.</li>
<li><span class="step-title">CLI</span>Instala el Stripe CLI y corre <code>stripe login</code>. Después, <code>bash scripts/listen.sh</code> te dará el <code>whsec_</code>.</li>
</ol>
<p>Los tokens de prueba que usa la guía {DOC}: <code>pm_card_visa</code> (aprobada), <code>pm_card_chargeDeclined</code> (rechazada) y <code>pm_card_authenticationRequired</code> (pide 3D Secure; aquí no hay navegador para hacerlo, así que termina como <code>failed</code>).</p>
''' + F.figure(F.svg("fc1cla", 770, 130, "Tres secretos distintos",
                      "La clave restringida permite llamar a Stripe; el whsec verifica lo que Stripe manda; el secreto del comercio firma lo que la pasarela manda.",
                      [F.box(20, 30, 230, 66, "rk_test_…", ("tú → Stripe", "permisos mínimos"), layer="external", mono=True),
                       F.box(270, 30, 230, 66, "whsec_…", ("Stripe → tú", "verificar su firma"), layer="service", mono=True),
                       F.box(520, 30, 230, 66, "secreto del comercio", ("tú → tienda", "firmar tu aviso"), layer="client")]),
                  "Tres direcciones, tres secretos. Filtrar uno no abre las otras dos."),
           "La clave es restringida y de prueba. <code>ProviderConfig</code> se niega a arrancar con una que no empiece por <code>rk_test_</code> o <code>sk_test_</code>.",
           "Usar la <code>sk_</code> con todos los permisos: es más rápido de configurar y, filtrada, sirve para todo lo que tu cuenta puede hacer.",
           "La clave sin un permiso da 502 en la api; el log dice <code>CONFIG</code> con el <code>request id</code> de Stripe."))

    w(step("paso-base", "Paso 2. Las tablas, los permisos y la réplica",
           '<p>Casi todas las reglas importantes viven en este archivo: los montos como <code>bigint</code> en centavos, las transiciones de estado, el ledger que suma cero y quién puede hacer qué.</p>\n'
           + F.fig_tablas() + files("src/main/resources/db/migration/V1__pasarela.sql", "db/init/10-roles.sh", "db/replica.sh")
           + '<p><code>replica.sh</code> copia el primario con <code>pg_basebackup -R</code> la primera vez; desde ahí aplica su WAL a medida que llega. Es <a href="../modules/m05-bases-de-datos.html#replicacion">replicación en segundo plano (M05)</a>: el primario no espera a la réplica.</p>\n',
           "Las invariantes van en la base (<code>CHECK</code>, <code>UNIQUE</code>, triggers y <code>GRANT</code>), no solo en Java. Un segundo servicio, un script o una sesión de <code>psql</code> pasan por las mismas reglas.",
           "Validar solo en la aplicación. Es más fácil de probar y de cambiar, pero protege únicamente las escrituras que pasan por ese código.",
           "Los scripts de <code>db/init</code> corren solo cuando el volumen está vacío. Si cambias un rol o la migración: <code>docker compose down -v</code> (borra los datos del laboratorio)."))

    w(step("paso-estados", "Paso 3. El pago como máquina de estados",
           '<p>Un pago no es un booleano. Entre "aprobado" y "rechazado" hay un tercer caso real: no sabes. Ese estado se llama <code>unknown</code> y tiene su propia salida.</p>\n'
           + F.fig_estados()
           + java("payment/PaymentStatus.java", "payment/Payment.java", "payment/NewPayment.java", "payment/PaymentView.java", "payment/PaymentStore.java")
           + '<p>El proveedor entra por una interfaz, para que las pruebas corran sin red. <code>StripeProvider</code> crea un <code>PaymentIntent</code> ya confirmado, con la clave <code>pay-{id}</code> hacia Stripe, y traduce cada excepción por su tipo. Lo que no permite afirmar que no se cobró es <code>UNKNOWN</code>.</p>\n'
           + java("provider/Provider.java", "provider/ProviderPayment.java", "provider/ProviderException.java", "provider/StripeProvider.java", "provider/ChaosProvider.java", "config/ProviderConfig.java"),
           f'La clave hacia Stripe sale del id del pago, no se genera en cada intento. Stripe devuelve el resultado guardado de una clave repetida, también si fue un 500, y puede borrarlas pasadas 24&#8239;h {DOC}.',
           "Tratar un timeout como rechazo. La tienda cobraría otra vez por otro lado a un cliente que quizás ya pagó.",
           "Como Stripe también repite un 500 guardado, insistir con la misma clave puede no sacar nunca el pago de <code>unknown</code>. La salida es la conciliación, que busca el cobro en la lista del proveedor."))

    w(step("paso-ledger", "Paso 4. El ledger",
           '<p><code>payments</code> dice en qué estado está un cobro. El <dfn data-term="ledger">ledger</dfn> dice dónde está el dinero <a href="../modules/m27-pagos-stripe.html#ledger">(M27)</a>. El saldo de una tienda no es una columna que se actualiza: es la suma de sus líneas.</p>\n'
           + F.fig_asiento() + java("payment/Ledger.java"),
           "Signo en una sola columna y suma cero por asiento, comprobada al <code>COMMIT</code>. El reembolso copia las líneas del cobro al revés, así que devuelve exactamente lo que se anotó aunque la comisión del comercio haya cambiado.",
           "Una columna <code>balance</code> por comercio. Leerla es inmediato, pero no explica cómo llegó a ese número y cada cobro de la misma tienda compite por el lock de la misma fila. Con muchos asientos, sumar se vuelve caro y se agrega un saldo materializado que se pueda recalcular.",
           "Este ledger no anota la comisión que Stripe te cobra a ti ni el depósito a tu banco. <code>provider</code> solo crece con los cobros y baja con los reembolsos."))

    w(step("paso-apply", "Paso 5. Un solo lugar que cambia el estado",
           '<p>El resultado de un cobro puede llegar por cuatro caminos. Si cada uno escribiera por su cuenta, tarde o temprano dos anotarían el mismo cobro. Todos terminan en <code>apply()</code>. El aviso al comercio se guarda ahí mismo, en una <dfn data-term="outbox">outbox</dfn>: o quedan el estado, el asiento y el aviso, o no queda nada.</p>\n'
           + F.fig_apply() + java("payment/PaymentService.java", "payment/Outbox.java"),
           "Bloquear la fila del pago con <code>FOR UPDATE</code> y mirar el estado antes de escribir. <code>UNIQUE (payment_id, kind)</code> queda como segunda red.",
           "Mandar el webhook desde la request que cobró. Si el proceso muere entre el <code>COMMIT</code> y el envío, el comercio no se entera nunca; si envía antes del <code>COMMIT</code>, puede avisar de algo que no quedó.",
           "Si lo que dice Stripe no coincide en monto o moneda, <code>apply()</code> no escribe: deja un error en el log y la conciliación lo reporta."))

    w(step("paso-idem", "Paso 6. La clave de idempotencia y la API",
           '<p>Una <dfn data-term="idempotencia">clave de idempotencia</dfn> hace que un <code>POST</code> se pueda repetir <a href="../modules/m27-pagos-stripe.html#idempotencia">(M27)</a>. La clave y el pago nacen en la misma transacción; la llamada a Stripe va fuera de ella, protegida por un lease de 60&#8239;s.</p>\n'
           + F.fig_idem() + java("idem/Begin.java", "idem/IdempotencyKeys.java")
           + '<p>El parser lee el body nodo por nodo: un <code>amount</code> de <code>10.99</code> se rechaza en lugar de convertirse en <code>10</code>.</p>\n'
           + java("web/Merchant.java", "web/ApiKeyFilter.java", "web/NewPaymentParser.java", "web/ApiError.java", "web/ApiExceptionHandler.java", "web/PaymentController.java"),
           "Una respuesta definitiva se guarda y se repite tal cual. Una incierta (202, 502, 503) no se guarda: la misma clave vuelve a ejecutar, sobre el mismo pago.",
           "Buscar un pago parecido (mismo monto y referencia) antes de cobrar. Dos compras iguales y legítimas existen, y dos requests simultáneas no se ven entre sí.",
           "Un 502 o un 503 no significa que no se vaya a cobrar: el pago quedó <code>pending</code> y el resolver lo intentará. La tienda tiene que repetir la clave o esperar el webhook, nunca abrir otro cobro."))

    w(step("paso-replica", "Paso 7. Leer de la réplica sin perder lo que escribiste",
           '<p>Cada escritura responde con <code>Pasarela-LSN</code>: la posición del WAL del primario en ese momento. Quien la devuelve en <code>Pasarela-Min-LSN</code> solo recibe datos de una réplica que ya la alcanzó. Es <dfn data-term="read-your-writes">read your writes</dfn> <a href="../modules/m05-bases-de-datos.html#read-your-writes">(M05)</a> pedido por el cliente.</p>\n'
           + F.figure(F.svg("fc1lsn", 770, 170, "La decisión de lectura",
                            "Sin LSN mínimo se lee la réplica. Con LSN mínimo se compara con lo que la réplica ya aplicó: si llegó, réplica; si no, o si no responde, primario.",
                            [F.box(20, 55, 200, 60, "GET", "¿trae Min-LSN?", mono=True),
                             F.box(290, 55, 210, 60, "replay_lsn >= min", "preguntado a la réplica", mono=True),
                             F.box(560, 15, 190, 50, "réplica", cls="dg-ok"), F.box(560, 105, 190, 50, "primario", cls="dg-warnbox"),
                             F.arrow("M222 85 H286"), F.text(254, 77, "sí"), F.arrow("M502 75 L556 45"), F.text(520, 50, "sí"),
                             F.arrow("M502 95 L556 125"), F.text(520, 128, "no"),
                             F.arrow("M120 53 C200 0 420 0 556 30"), F.text(330, 24, "no trae")]),
                      "Sin el header no hay promesa: la lectura puede venir atrasada.")
           + java("config/ReplicaDb.java", "config/ReplicaConfig.java", "web/ReadRouter.java"),
           "El cliente lleva la marca. El servidor no guarda quién escribió qué y funciona con varias instancias de la api.",
           "Leer siempre del primario: correcto y sin headers, pero la réplica no descarga nada. O esperar a la réplica en cada <code>COMMIT</code> (<code>synchronous_commit = remote_apply</code>): todas las escrituras pagan la latencia y se detienen si la réplica cae.",
           "Un cliente que no manda el header puede ver un 404 de un pago recién creado. Eso se provoca en la falla 3."))

    w(step("paso-entrada", "Paso 8. El webhook de Stripe, la inbox y el resolver",
           f'<p>Stripe avisa por <dfn data-term="webhook">webhook</dfn> y reintenta si no contestas; en producción, durante hasta tres días {DOC}. Un aviso puede llegar repetido, tarde o desordenado. Por eso no se aplica el evento: se vuelve a leer el cobro.</p>\n'
           + F.fig_inbox() + java("webhook/StripeWebhookController.java", "worker/ProviderEventWorker.java", "worker/Resolver.java"),
           "Dos caminos para cerrar un pago abierto: el webhook (rápido, puede no llegar) y el resolver, que insiste con la misma clave durante 23&#8239;h.",
           "Depender solo del webhook. Si tu endpoint está mal configurado, los pagos quedan abiertos sin que nada lo note.",
           "El resolver puede cobrar un minuto después a un comercio que recibió un error. Es deliberado: la request fue aceptada y el comercio tiene la clave para preguntar qué pasó."))

    w(step("paso-salida", "Paso 9. Avisar al comercio, firmado y con reintentos",
           '<p>Ahora la pasarela es quien manda webhooks <a href="../modules/m27-pagos-stripe.html#webhooks-envio">(M27)</a>. La firma es un <dfn data-term="hmac">HMAC</dfn> de la hora y el body, el mismo esquema de Stripe. La tienda de ejemplo muestra lo que tiene que hacer quien recibe.</p>\n'
           + F.fig_firma() + java("signing/WebhookSignature.java", "worker/Dispatcher.java", "tienda/ReceiverController.java") + F.fig_reintentos(),
           "Entrega al menos una vez: se reintenta con el mismo body y el mismo id de evento, y el receptor deduplica. <code>FOR UPDATE SKIP LOCKED</code> permite varios workers.",
           "Prometer exactamente una vez. Si la tienda procesa y su 200 se pierde, el emisor no puede distinguirlo de un fallo.",
           "La URL del comercio la pone la pasarela al darlo de alta. Si dejas que el comercio la edite, el worker se vuelve una puerta de SSRF hacia tu red: valida destino y resolución antes de enviar."))

    w(step("paso-conciliacion", "Paso 10. La conciliación diaria",
           '<p>La <dfn data-term="conciliacion">conciliación</dfn> compara tus pagos de un día con los que el proveedor dice tener <a href="../modules/m27-pagos-stripe.html#conciliacion">(M27)</a>. Es la red que atrapa lo que los demás mecanismos dejaron pasar. Primero va la versión en serie.</p>\n'
           + F.fig_concilia() + java("worker/Lookup.java", "worker/SequentialLookup.java")
           + pre(J + "worker/LookupConfig.java", "tradicional/LookupConfig.java")
           + java("worker/Reconciler.java", "worker/AdminController.java", "worker/Jobs.java"),
           "Corrige solo lo que no admite dudas (pagos abiertos y reembolsos confirmados) y deja escrito todo lo demás.",
           "Que la conciliación iguale tus datos a los del proveedor. Un bug propio quedaría borrado junto con la evidencia.",
           "Se concilia por fecha de creación, en UTC. Un reembolso hecho desde el Dashboard sobre un pago viejo no aparece en la corrida de hoy: para eso está el webhook <code>charge.refunded</code>."))

    w('<h3 id="paso-scripts">Paso 11. Los scripts y el primer arranque</h3>\n<p>Los scripts usan <code>curl</code> y corren en bash (en Windows, Git Bash), desde la carpeta del proyecto. El <code>Dockerfile</code> copia el jar, así que primero se construye.</p>\n')
    w(F.figure(F.svg("fc1arr", 770, 110, "Orden de arranque",
                     "Primero se construye el jar, después arrancan el primario, la migración, la réplica y por último los tres procesos.",
                     [F.box(10 + i * 154, 25, 130, 60, a, b, mono=True) for i, (a, b) in enumerate(
                         [("mvn package", "el jar"), ("postgres", "healthy"), ("migrate", "termina"), ("replica", "healthy"), ("api…", "3 procesos")])]
                     + [F.arrow(f"M{142 + i * 154} 55 H{160 + i * 154}") for i in range(4)]),
               "Compose respeta ese orden con <code>depends_on</code> y los healthchecks."))
    w(files("scripts/lib.sh", "scripts/listen.sh", "scripts/pagar.sh", "scripts/f1-duplicado.sh", "scripts/f2-timeout.sh", "scripts/f3-replica.sh", "scripts/f4-descuadre.sh"))
    w(shell('''mvn -DskipTests package
cp .env.example .env              # y completa las dos claves de Stripe
bash scripts/listen.sh            # en otra terminal: copia el whsec_ a .env
docker compose up -d --build --wait
bash scripts/pagar.sh 2500'''))
    w('''<aside class="callout callout--done"><p class="callout-label">Qué ya funciona</p>
<p>El último comando tiene que mostrar <code>HTTP/1.1 201</code>, un header <code>Pasarela-LSN</code> y un JSON con <code>"status":"succeeded"</code>. El pago aparece en el Dashboard de Stripe con tu <code>payment_id</code> en la metadata, y <code>docker compose logs tienda</code> muestra <code>Aviso payment.succeeded nuevo</code>.</p></aside>

<h2 id="decisiones">Decisiones guiadas</h2>
<p>Ocho preguntas sobre lo que acabas de construir.</p>
<div data-exercise="c1-pagos"></div>

<h2 id="comprueba">Cómo comprobar que funciona</h2>
<h3 id="comprueba-pruebas">Las pruebas</h3>
<p>Necesitan Docker (Testcontainers levanta un PostgreSQL) y no tocan Stripe: usan <code>FakeProvider</code>. Con los archivos de esta sección, <code>mvn verify</code> tiene que terminar con 18 pruebas sin fallos.</p>
''')
    w(files("src/test/resources/roles.sql", T + "TestcontainersConfig.java", T + "FakeProvider.java", T + "IntegrationTest.java",
            T + "PaymentFlowTest.java", T + "IdempotencyTest.java", T + "LedgerTest.java", T + "SignatureTest.java",
            T + "DispatcherTest.java", T + "ReconciliationTest.java"))
    w(f'<p>No hay prueba de carga contra Stripe: su documentación pide no usar el entorno de pruebas para medir carga {DOC}, porque sus límites y su latencia no son los de producción.</p>\n')

    w('<h3 id="comprueba-duplicado">Falla 1: el pago duplicado</h3>\n')
    w(F.fig_dup())
    w(shell("bash scripts/f1-duplicado.sh"))
    w('<p><b>Qué tiene que pasar:</b> de las dos simultáneas, una responde 201 y la otra 409, o 201 con <code>Idempotent-Replayed: true</code> si la primera ya había terminado. La tercera es un replay. La consulta final muestra una fila: <code>succeeded</code> con 1 asiento.</p>\n')

    w('<h3 id="comprueba-timeout">Falla 2: el resultado desconocido</h3>\n')
    w(F.fig_timeout())
    w(shell("bash scripts/f2-timeout.sh"))
    w('<p><b>Qué tiene que pasar:</b> el primer intento responde 202 con <code>"status":"unknown"</code>, y en el Dashboard el cobro ya existe. El segundo responde 201 con <code>succeeded</code> y el mismo <code>pi_</code>: un solo cobro. Con <code>stripe listen</code> corriendo, el webhook puede resolverlo antes de que llegues a repetir; la primera consulta ya dirá <code>succeeded</code>.</p>\n')

    w('<h3 id="comprueba-replica">Falla 3: la réplica atrasada</h3>\n')
    w(F.fig_replica())
    w(shell("bash scripts/f3-replica.sh"))
    w('<p><b>Qué tiene que pasar:</b> con el replay pausado, el primer <code>GET</code> responde 404, porque leyó la réplica, y el segundo 200 con <code>Pasarela-Read-From: primary</code>. El <span class="no-autolink">lag</span> de una réplica real es <dfn data-term="replication-lag">replication lag</dfn>; aquí se exagera con <code>pg_wal_replay_pause()</code> para que lo veas.</p>\n')

    w('<h3 id="comprueba-descuadre">Falla 4: el asiento descuadrado</h3>\n')
    w(F.fig_descuadre())
    w(shell("bash scripts/f4-descuadre.sh"))
    w('<p><b>Qué tiene que pasar:</b> el <code>COMMIT</code> falla con un error que contiene <code>descuadrado: 2 líneas, suma -1</code>; el <code>DELETE</code> falla con <code>permission denied</code>; y la suma final del ledger es 0.</p>\n')

    w('<h3 id="comprueba-avisos">Falla extra: la tienda caída y el aviso falso</h3>\n')
    w(F.figure(F.svg("fc1avi", 770, 120, "Dos maneras de no aceptar un aviso",
                     "Con la tienda fallando, el aviso queda pendiente y se reintenta. Un aviso sin firma válida se rechaza con 401.",
                     [F.box(20, 30, 340, 60, "TIENDA_FAIL=true", "500: attempts sube y se reintenta", cls="dg-warnbox", mono=True),
                      F.box(400, 30, 350, 60, "curl sin firma", "401: nada se guarda", cls="dg-bad", mono=True)]),
               "Fallar es distinto de mentir: lo primero se reintenta, lo segundo se rechaza."))
    w(shell('''TIENDA_FAIL=true docker compose up -d --wait tienda
bash scripts/pagar.sh 2600
docker compose exec -T postgres psql -U app -d app -c \\
  "SELECT type, attempts, last_error, delivered_at FROM webhook_deliveries ORDER BY next_attempt_at DESC LIMIT 3"
docker compose up -d --wait tienda
curl -i -X POST http://localhost:8090/webhooks/pasarela/1 -d '{"id":"x","type":"payment.succeeded"}\''''))
    w('<p><b>Qué tiene que pasar:</b> la consulta muestra <code>HTTP 500</code> y <code>attempts</code> creciendo; al volver la tienda, <code>delivered_at</code> se llena en el siguiente intento. El <code>curl</code> recibe 401.</p>\n')

    w('''<h3 id="comprueba-conciliar">Conciliar hoy</h3>
''')
    w(F.figure(F.svg("fc1hoy", 770, 100, "Una corrida a mano",
                     "Se llama al worker con el token, compara el día y devuelve el informe.",
                     [F.box(20, 20, 200, 56, "POST /admin/…", "Admin-Token", mono=True), F.box(290, 20, 200, 56, "Reconciler", "compara el día"),
                      F.box(560, 20, 190, 56, "informe", "checked e items", cls="dg-ok"), F.arrow("M222 48 H286"), F.arrow("M492 48 H556")]),
               "La corrida queda también en <code>reconciliation_runs</code> y <code>reconciliation_items</code>."))
    w(shell('curl -s -X POST "http://localhost:8081/admin/conciliacion?day=$(date -u +%F)" -H "Admin-Token: admin-local"'))
    w('<p><b>Qué tiene que pasar:</b> un JSON con <code>checked</code> igual a tus pagos de hoy y, si todo coincide, <code>items</code> vacío. Puede aparecer <code>no_existe_aqui</code> si borraste los volúmenes: Stripe recuerda los cobros que tu base ya no tiene.</p>\n')

    w('''<h2 id="hilos">La versión con hilos</h2>
<p>La conciliación pasa casi todo su tiempo esperando: un <code>retrieve</code> a Stripe por cada pago que no vino en la lista. Esperas independientes, así que se pueden solapar. La teoría de hilos, locks y deadlock está en la guía AH "Hilos en Java"; aquí va solo lo que cambia.</p>
''')
    w(F.fig_hilos())
    w('<p>Cambian dos archivos: uno nuevo, <code>ParallelLookup</code>, y <code>LookupConfig</code>, que ahora elige según <code>RECONCILIATION_PARALLELISM</code>. <code>Reconciler</code> no se toca.</p>\n')
    w(java("worker/ParallelLookup.java", "worker/LookupConfig.java"))
    w('''<h3 id="hilos-fallas">Las fallas de concurrencia, con JUnit</h3>
<p>Seis pruebas más: con ellas, <code>mvn verify</code> tiene que terminar con 24 sin fallos. <code>CyclicBarrier</code> suelta todos los hilos a la vez, <code>CountDownLatch</code> detiene una conciliación a la mitad y <code>@Timeout</code> convierte un deadlock en una prueba roja.</p>
''')
    w(F.figure(F.svg("fc1con2", 770, 150, "Qué prueba cada falla de concurrencia",
                     "Ocho clics con la misma clave, ocho aplicaciones del mismo resultado, dos conciliaciones del mismo día y una consulta colgada.",
                     [F.box(20, 20, 355, 50, "8 POST con la misma clave", "frena la PK de idempotency_keys"),
                      F.box(395, 20, 355, 50, "8 apply() del mismo cobro", "frena FOR UPDATE y UNIQUE"),
                      F.box(20, 85, 355, 50, "2 conciliaciones del mismo día", "frena el índice único parcial"),
                      F.box(395, 85, 355, 50, "1 retrieve que no responde", "frena el plazo por lote")]),
               "Cada carrera la corta la base o un plazo explícito, no un <code>synchronized</code>."))
    w(files(T + "ConcurrencyTest.java", T + "ParallelLookupTest.java"))
    w('''<div class="table-wrap"><table class="t">
<thead><tr><th></th><th>En serie</th><th>Con hilos virtuales</th></tr></thead>
<tbody>
<tr><td>Tiempo con N consultas de latencia L y límite k</td><td>N × L</td><td>cerca de techo(N / k) × L</td></tr>
<tr><td>Una consulta colgada</td><td>detiene a las que siguen hasta el timeout del SDK</td><td>ocupa un permiso; el lote tiene plazo</td></tr>
<tr><td>Límite de Stripe</td><td>difícil de alcanzar</td><td>lo alcanzas si k es alto</td></tr>
<tr><td>Quién escribe en la base</td><td>un hilo</td><td>un hilo</td></tr>
</tbody></table></div>
<p>Con el ejemplo de 200 consultas y 8 permisos son 25 tandas en lugar de 200 esperas. Para probarlo: pon <code>RECONCILIATION_PARALLELISM=8</code> en <code>.env</code>, corre <code>docker compose up -d --wait worker</code> y compara la duración de dos corridas. Solo verás diferencia si hay pagos fuera de la lista del día; la lista en sí se pide igual en las dos versiones.</p>

<h2 id="repositorio">Tu repositorio</h2>
<div class="pj-repo" data-repo="c1">
<p class="pj-repo-head">Sube el proyecto a un repositorio propio, por ejemplo <code>c1-pasarela</code>, y pega aquí el enlace. Antes de subirlo, comprueba que <code>git status</code> no muestre <code>.env</code>.</p>
<ul class="pj-checks">
<li data-check="verify">Las 24 pruebas pasan con <code>mvn verify</code>.</li>
<li data-check="pago">Cobraste con <code>pm_card_visa</code> y viste el pago, su asiento y el aviso en la tienda.</li>
<li data-check="duplicado">El pago duplicado dejó un solo cobro y un solo asiento.</li>
<li data-check="timeout">Viste un pago en <code>unknown</code> y lo cerraste sin cobrar dos veces.</li>
<li data-check="replica">Con la réplica pausada viste el 404 y lo evitaste con el LSN.</li>
<li data-check="descuadre">La base rechazó el asiento descuadrado.</li>
<li data-check="aviso">La tienda rechazó un aviso sin firma y recibió uno reintentado.</li>
<li data-check="concilia">Corriste la conciliación de hoy y entendiste cada hallazgo.</li>
</ul>
</div>

<h2 id="conectar">Cómo conectar</h2>
<p>Este proyecto funciona solo. Si quieres juntarlo con guías anteriores:</p>
<ul class="pj-connect">
<li><p class="pj-connect-title">Con A04, réplicas</p><p>Allí la réplica era el tema; aquí es un detalle de la lectura. El LSN en un header es la forma más pequeña de <a href="../modules/m05-bases-de-datos.html#read-your-writes">leer lo que escribiste</a>.</p></li>
<li><p class="pj-connect-title">Con A07, Kubernetes</p><p>La misma imagen con tres perfiles son tres Deployments. El healthcheck ya existe en <code>/actuator/health</code>, y varios workers conviven gracias a <code>SKIP LOCKED</code> y a las claves hacia Stripe.</p></li>
<li><p class="pj-connect-title">Con A09, colas</p><p><code>webhook_deliveries</code> es la misma <span class="no-autolink">outbox</span>, con HTTP como destino en lugar de un broker.</p></li>
<li><p class="pj-connect-title">Con A10, circuit breaker</p><p>Las llamadas a Stripe son donde va: con el circuito abierto, responde 503 sin crear un pago que luego habrá que resolver.</p></li>
<li><p class="pj-connect-title">Con A13, OAuth</p><p>La clave fija por comercio se cambia por <span class="no-autolink">client credentials</span> con tokens que vencen.</p></li>
<li><p class="pj-connect-title">Con A14, observabilidad</p><p>Las métricas que importan: pagos en <code>unknown</code> y su antigüedad, avisos con <code>failed_at</code> y hallazgos de la conciliación.</p></li>
<li><p class="pj-connect-title">Con A15, idempotencia</p><p>A15 es la tienda con Checkout; esta guía es quien está detrás de muchas tiendas. La clave de idempotencia es la misma idea, ahora con el comercio como dueño.</p></li>
</ul>
''')
    return "".join(b)


META = {"id": "c1", "num": "C1", "file": "c1-pagos.html", "title": "Pagos distribuidos",
        "desc": "Guía C1: una pasarela de pagos en chico con Java y PostgreSQL: estados, ledger de doble entrada, "
                "webhooks HMAC, conciliación y réplicas.",
        "lead": "Una pasarela de pagos para tiendas, en chico: cobrar una sola vez, anotar cada centavo y saber qué hacer cuando no sabes qué pasó.",
        "block": "Bloque 6", "time": "10 a 12 h", "mods": "M05, M27, Checkpoint A", "exercises": True}


def main():
    body = build_body()
    frag = SRC / "c1.frag.html"
    frag.write_text("<!--META " + json.dumps(META, ensure_ascii=False) + " -->\n" + body, encoding="utf-8", newline="\n")
    argv, sys.argv = sys.argv, sys.argv[:1]
    import mkguide
    sys.argv = argv
    mkguide.ROOT = ROOT
    mkguide.build(frag)
    frag.unlink()
    every = {p.relative_to(SRC).as_posix() for p in SRC.rglob("*") if p.is_file()}
    print("fuentes sin incrustar:", sorted(every - set(USED)) or "ninguna")


if __name__ == "__main__":
    main()
