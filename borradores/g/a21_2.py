# A21, primera mitad: objetivos, excusa, antes de empezar, endpoints, dependencias e infraestructura.
from a21_1 import *  # noqa: F403

J = "chat/src/main/java/lab/chat/"


def arch():
    s = Svg("fa21arch", "El chat de A21: qué corre dónde y qué viaja por cada flecha",
            "Fuera de Docker Compose, el navegador y tu terminal. Dentro, en fila: Nginx, Spring Cloud Gateway y el "
            "servicio chat. Chat habla con Ollama, que corre el modelo, y con PgBouncer, que tiene delante a PostgreSQL. "
            "Flyway, dentro de chat, va directo a PostgreSQL. Las pruebas usan Testcontainers aparte.", 770, 330)
    s.rect(150, 26, 612, 296, "dg-frame")
    s.text(160, 18, "compose: a21-chat", "dg-group", "start")
    s.box(12, 60, 112, 50, "navegador", "127.0.0.1:8021", layer="client", part="navegador")
    s.box(12, 140, 112, 50, "tu terminal", "scripts/*.sh", layer="client", part="terminal")
    s.box(12, 250, 112, 50, "mvn test", "Testcontainers", part="pruebas")
    s.box(168, 60, 110, 70, "Nginx", "web y /api", layer="edge", part="nginx")
    s.box(326, 60, 116, 70, "gateway", "SC Gateway", layer="edge", part="gateway")
    s.box(490, 60, 110, 70, "chat", "Spring MVC", layer="service", part="chat")
    s.box(642, 60, 108, 70, "Ollama", "el modelo", layer="gpu", part="ollama")
    s.box(490, 170, 110, 50, "PgBouncer", "transaction", layer="db", part="pgbouncer")
    s.box(490, 256, 110, 50, "PostgreSQL", "chat", layer="db", part="postgres")
    s.line("M124 85 H166")
    s.line("M124 165 H146 V112 H166")
    s.line("M278 95 H324")
    s.line("M442 95 H488")
    s.line("M600 95 H640")
    s.line("M545 130 V168")
    s.line("M545 220 V254")
    s.line("M600 115 H624 V281 H602", "dg-feedback")
    for x, y, n in ((146, 72, 1), (301, 82, 2), (465, 82, 3), (621, 82, 4), (560, 150, 5), (560, 237, 6), (638, 200, 7)):
        s.pin(x, y, n)
    return figure(s.render(),
                  "Todo lo que vas a levantar. Escribes dos servicios pequeños (<code>gateway</code> y <code>chat</code>) "
                  "y una página. La flecha punteada es Flyway, que no pasa por PgBouncer.", arch=True)


def intro():
    o = []
    o.append('''<section class="objectives" data-toc="skip" aria-labelledby="obj">
  <h2 class="plain" id="obj">Al terminar podrás</h2>
  <ul>
    <li>Transmitir la respuesta de un modelo con <span class="no-autolink">SSE</span> desde Spring AI hasta el navegador, pasando por Spring Cloud Gateway y Nginx sin que nadie la acumule.</li>
    <li>Cancelar la generación cuando el cliente se va, y decidir qué se guarda de una respuesta cortada.</li>
    <li>Guardar conversaciones en PostgreSQL sin retener una conexión mientras el modelo escribe.</li>
    <li>Armar el contexto con una ventana deslizante y un resumen, con la cuenta de tokens a la vista.</li>
    <li>Generar títulos y resúmenes en segundo plano sin quitarle el modelo a quien está esperando.</li>
    <li>Sobrevivir a un doble envío, a Ollama caído y a un proceso que muere a mitad de una respuesta.</li>
  </ul>
</section>

<h2 id="excusa">La excusa</h2>

<p>En la oficina quieren «un chat como ese, pero nuestro»: en una computadora común, sin mandar nada afuera, con un modelo chico. La primera versión son veinte líneas: recibir el texto, llamar a Ollama, devolver la respuesta. Funciona con una persona. Con tres, el navegador se queda en blanco medio minuto, alguien cierra la pestaña y el modelo sigue escribiendo para nadie, otro hace doble clic y aparecen dos respuestas, y a los veinte turnos el modelo olvida de qué hablaban.</p>
<p>Esta guía construye la versión que aguanta eso. El modelo es lo menos importante: con 0.5 mil millones de parámetros va a equivocarse a menudo. Lo que aprendes es todo lo que lo rodea, que es lo mismo con un modelo grande (<a href="../modules/m20-producto-chatgpt.html#producto">M20</a>).</p>
''')
    o.append(arch())
    o.append("<p>Cada flecha numerada es una conversación entre dos piezas:</p>\n")
    o.append(table(["#", "De → a", "Protocolo y formato", "Ejemplo", "Con qué permiso"], [
        ["1", "navegador y terminal → Nginx", "HTTP/1.1 al 8021; JSON de ida, <code>text/event-stream</code> de vuelta", "<code>POST /api/conversations/{id}/messages</code>", "ninguno: no hay login; solo escucha en <code>127.0.0.1</code>"],
        ["2", "Nginx → gateway", "HTTP/1.1 al 8080, sin buffering", "la misma request", "ninguno, red de compose"],
        ["3", "gateway → chat", "HTTP/1.1 al 8080", "<code>Path=/api/**</code>", "ninguno"],
        ["4", "chat → Ollama", "HTTP al 11434, JSON por líneas", "<code>POST /api/chat</code>", "ninguno"],
        ["5", "chat → PgBouncer", "protocolo de PostgreSQL al 5432", "<code>INSERT INTO messages …</code>", "rol <code>chat_app</code>: leer, insertar y actualizar filas"],
        ["6", "PgBouncer → PostgreSQL", "protocolo de PostgreSQL, 4 conexiones", "la consulta de la flecha 5", "el mismo rol"],
        ["7", "chat (Flyway) → PostgreSQL", "JDBC directo, al arrancar", "<code>CREATE TABLE messages</code>", "rol <code>chat</code>, dueño de las tablas"],
    ]))
    o.append("<p>Tres fronteras. Nada sale de tu máquina salvo la descarga de imágenes, dependencias y el modelo. La aplicación entra a la base con un rol que no puede borrar ni cambiar tablas. Y el texto que escribe el modelo es un dato que no es de fiar: la página lo muestra como texto, nunca como HTML.</p>\n")
    o.append('<h3 id="excusa-turno">Un turno, antes de entrar en detalle</h3>\n')
    o.append(seqfig("fa21turno", "Un turno de chat de punta a punta",
                    "El navegador envía un mensaje; chat guarda la pregunta y una respuesta pendiente, pide al modelo, reenvía cada token y al final guarda la respuesta.",
                    [("web", "navegador"), ("api", "chat"), ("db", "PostgreSQL"), ("llm", "Ollama")],
                    [("web", "api", "POST mensaje + clave", "req"), ("api", "db", "INSERT pregunta y pendiente", "req"),
                     ("note", "db", "commit: conexión libre"), ("api", "llm", "prompt con la ventana", "req"),
                     ("llm", "api", "token, token, token…", "res"), ("api", "web", "event: token", "res"),
                     ("api", "db", "UPDATE respuesta completa", "req"), ("api", "web", "event: done", "res"),
                     ("api", "llm", "título y resumen, después", "async")],
                    "La base se toca antes y después de generar, no durante."))

    o.append('<h2 id="antes">Antes de empezar</h2>\n')
    o.append('<p>Necesitas JDK 25, Docker con Compose, y bash con <code>curl</code> (en Windows, Git Bash). Compruébalo con <code>java -version</code>, <code>docker compose version</code> y <code>curl --version</code>. Maven no hace falta instalarlo: el wrapper de Spring Initializr y la imagen de construcción lo traen.</p>\n')
    o.append('<h3 id="ae-token">Tokens y ventana de contexto</h3>\n<p>Un modelo no lee letras: lee <dfn data-term="token">tokens</dfn>. La <dfn data-term="context-window">ventana de contexto</dfn> es cuántos puede mirar a la vez, contando lo que le mandas y lo que responde. No recuerda nada entre una request y otra: en cada turno le mandas otra vez la conversación (<a href="../modules/m16-context-windows.html#limites">M16</a>).</p>\n')
    s = Svg("fa21ctx", "La ventana de 2048 tokens repartida",
            "De 2048 tokens, 512 quedan para la respuesta, 100 de margen y 1436 para el prompt: sistema, resumen, pares recientes y la pregunta.", 770, 130)
    for x, w, a, b, cls in ((10, 90, "sistema", "≈30", "dg-box"), (100, 130, "resumen", "≤ ≈300", "dg-box"),
                            (230, 210, "pares recientes", "lo que entre", "dg-box--em"), (440, 100, "pregunta", "≤ 504", "dg-box"),
                            (540, 40, "", "100", "dg-warnbox"), (580, 180, "respuesta", "≤ 512", "dg-ok")):
        s.rect(x, 30, w, 54, "dg-box " + cls if cls == "dg-box--em" else cls)
        s.text(x + w / 2, 54, a, "dg-small")
        s.text(x + w / 2, 72, b, "dg-tiny")
    s.text(290, 112, "prompt: como máximo 2 048 − 512 − 100 = 1 436", "dg-small")
    o.append(figure(s.render(), "El presupuesto que aplica el código. Los tokens de cada texto se estiman; la sección de comprobación muestra cómo contrastarlo."))
    o.append('<h3 id="ae-sse">Server-Sent Events</h3>\n<p><dfn data-term="sse">SSE</dfn> es una respuesta HTTP que no termina: el servidor escribe eventos de texto a medida que los tiene. Cada evento son líneas <code>campo:valor</code> y una línea en blanco que lo cierra. Una línea que empieza con <code>:</code> es un comentario, y el cliente la ignora (<a href="../modules/m17-api-streaming.html#sse-formato">M17</a>).</p>\n')
    o.append(code("sse", 'event:start\ndata:{"userMessageId":1,"assistantMessageId":2}\n\nevent:token\ndata:{"t":"Hola"}\n\n:latido\n\nevent:done\ndata:{"status":"complete","promptTokens":0,"completionTokens":0}'))
    o.append("<p>Los ceros de <code>done</code> son de relleno: los números reales los pone Ollama. El tiempo hasta el primer <code>token</code> es el <dfn data-term=\"ttft\">TTFT</dfn>, y casi todo se va en que el modelo lea el prompt (<dfn data-term=\"prefill\">prefill</dfn>) antes de escribir la primera palabra.</p>\n")
    o.append('<h3 id="ae-pool">Una conexión de base es un recurso escaso</h3>\n<p>La aplicación tiene un <dfn data-term="connection-pool">pool</dfn> de 4 conexiones. Si una transacción dura lo que dura la generación, la quinta persona espera a que otra termine, aunque la base no esté haciendo nada.</p>\n')
    s = Svg("fa21pool", "Conexión tomada toda la generación contra dos transacciones cortas",
            "Arriba, la conexión queda ocupada de principio a fin del turno. Abajo, solo al principio y al final, y en medio está libre para otros.", 770, 150)
    s.text(10, 30, "Una transacción", "dg-small", "start")
    s.rect(150, 14, 600, 26, "dg-bad")
    s.text(450, 32, "conexión tomada mientras el modelo escribe", "dg-tiny")
    s.text(10, 90, "Dos cortas", "dg-small", "start")
    s.rect(150, 74, 60, 26, "dg-ok")
    s.text(180, 92, "tx 1", "dg-tiny")
    s.rect(214, 74, 472, 26, "dg-frame")
    s.text(450, 92, "conexión libre: la usan otras personas", "dg-tiny")
    s.rect(690, 74, 60, 26, "dg-ok")
    s.text(720, 92, "tx 2", "dg-tiny")
    s.line("M150 128 H750")
    s.text(450, 145, "tiempo del turno (sin escala)", "dg-tiny")
    o.append(figure(s.render(), "Con la segunda forma, el pool deja de limitar cuántas respuestas simultáneas hay. El límite pasa a ser el modelo."))

    o.append('<h2 id="endpoints">Los endpoints</h2>\n<p>Cuatro, todos bajo <code>/api</code>.</p>\n')

    def ep(method, path, desc, sec):
        return (f'<div class="endpoint">\n  <div class="ep-head"><span class="ep-method" data-m="{method}">{method}</span><code class="ep-path">{path}</code> {REF}</div>\n'
                f'  <p class="ep-desc">{desc}</p>\n  <div class="ep-body">\n{sec}  </div>\n</div>\n')

    def resp(*rows):
        return '<p class="ep-sec">Códigos de respuesta</p>\n<ul class="ep-responses">' + "".join(
            f'<li><span class="st st--{c[0]}xx">{c}</span><span>{t}</span></li>' for c, t in rows) + "</ul>\n"

    o.append(ep("POST", "/api/conversations", "Crea una conversación vacía.", resp(("201", '<code>{"id":"…"}</code>'))))
    o.append(ep("GET", "/api/conversations", "Las 50 conversaciones más recientes, con su título si ya tiene.", resp(("200", "Lista de <code>id</code>, <code>title</code>, <code>summary</code> y <code>summaryUpto</code>."))))
    o.append(ep("GET", "/api/conversations/{id}", "La conversación con todos sus mensajes y el estado de cada uno.", resp(("200", "El detalle."), ("404", "<code>not_found</code>."))))
    o.append(ep("POST", "/api/conversations/{id}/messages", "Envía un mensaje y devuelve la respuesta como stream.",
                '<p class="ep-sec">Request</p>\n' + code("http", 'POST /api/conversations/3f0c…/messages HTTP/1.1\nContent-Type: application/json\nIdempotency-Key: 2b0f7c1e-5d4a-4c39-8e21-9a6f3d0c5b88\n\n{"content":"Hola"}')
                + resp(("200", "<code>text/event-stream</code> con <code>start</code>, muchos <code>token</code> y <code>done</code> o <code>error</code>. Si la clave ya se completó, el texto guardado de una vez, con <code>replayed</code>."),
                       ("400", "Falta la clave, o el texto está vacío o pasa de 2000 caracteres."),
                       ("404", "<code>not_found</code>."),
                       ("409", "<code>in_progress</code> (esa clave se está respondiendo) o <code>generation_in_progress</code> (hay otra respuesta en curso). Con <code>Retry-After: 2</code>."),
                       ("422", "<code>key_reused</code>: la <dfn data-term=\"idempotency-key\">Idempotency-Key</dfn> ya se usó con otro texto."))))

    o.append('<h2 id="dependencias">Dependencias</h2>\n<p>Versiones comprobadas en Maven Central y en Docker Hub el 28 de diciembre de 2026: Java 25, Spring Boot 4.2.1, Spring AI 2.1.1 y Spring Cloud 2026.0.1, que se construye sobre Spring Boot 4.2.1.</p>\n')
    o.append(table(["Dependencia", "Servicio", "Para qué"], [
        ["<code>spring-boot-starter-webmvc</code>, <code>-validation</code>", "chat", "La API, <code>SseEmitter</code> y la validación del texto."],
        ["<code>spring-boot-starter-jdbc</code>, <code>-flyway</code>, <code>flyway-database-postgresql</code>, <code>postgresql</code>", "chat", "<code>JdbcClient</code>, transacciones cortas y la migración."],
        ["<code>spring-ai-starter-model-ollama</code>", "chat", "<code>ChatModel.stream</code> devuelve un <code>Flux</code> con un pedazo por token."],
        ["<code>spring-boot-starter-webmvc-test</code>, <code>spring-boot-testcontainers</code>, <code>testcontainers-postgresql</code>", "chat (test)", "PostgreSQL real en las pruebas y un modelo de mentira."],
        ["<code>spring-cloud-starter-gateway-server-webflux</code>", "gateway", "Las rutas. Es reactivo: un stream abierto no ocupa un hilo."],
    ]))
    o.append("<p>Genera cada proyecto en <code>start.spring.io</code> (así tienes <code>mvnw</code>), como en <a href=\"a00-laboratorio.html\">A00</a>, y reemplaza su <code>pom.xml</code> por estos.</p>\n")
    o.append(walk("chat/pom.xml", "xml", "chat", "Las dependencias del servicio de chat.", "Maven y el Dockerfile.", "Nada.", "<code>target/app.jar</code>."))
    o.append(walk("gateway/pom.xml", "xml", "gateway", "Las dependencias del gateway.", "Maven y el Dockerfile.", "Nada.", "<code>target/app.jar</code>."))
    return "".join(o)


def infra():
    o = ['<h2 id="infraestructura">La infraestructura</h2>\n<p>Así queda la carpeta:</p>\n',
         code("bash", """a21-chat/
├── compose.yaml, .env.example, .gitignore, .gitattributes
├── db/init/10-roles.sh
├── nginx/nginx.conf
├── web/            index.html, chat.css, app.js
├── scripts/        lib.sh, enviar.sh, cortar.sh, doble.sh
├── gateway/        pom.xml, Dockerfile, mvnw, src/
└── chat/           pom.xml, Dockerfile, mvnw, src/
    └── src/main/java/lab/chat/
        ├── context/  Exchange, Window, ContextBuilder
        ├── store/    MessageRow, ConversationRow, BeginResult, ConversationStore
        ├── gen/      Turn, Generation, GenerationService, Housekeeping, BackgroundJobs, Sweeper
        └── web/      ApiException, ApiErrors, SendRequest, ConversationController""")]
    s = Svg("fa21boot", "Orden de arranque según los healthcheck",
            "PostgreSQL primero; PgBouncer espera a que esté sano; chat espera a PgBouncer y a Ollama; gateway espera a chat y Nginx al gateway.", 770, 160)
    s.box(10, 20, 100, 50, "postgres", "pg_isready", layer="db")
    s.box(140, 20, 110, 50, "pgbouncer", "pg_isready", layer="db")
    s.box(140, 96, 110, 50, "ollama", "ollama list", layer="gpu")
    s.box(300, 20, 110, 50, "chat", "puerto 8080", layer="service")
    s.box(460, 20, 110, 50, "gateway", "puerto 8080", layer="edge")
    s.box(620, 20, 130, 50, "nginx", "/healthz", layer="edge")
    for d in ("M110 45 H138", "M250 45 H298", "M250 121 H355 V72", "M410 45 H458", "M570 45 H618"):
        s.line(d)
    o.append(figure(s.render(), "Cada flecha es un <code>depends_on</code> con <code>condition: service_healthy</code>: nadie arranca contra algo que todavía no contesta."))
    o.append(walk("compose.yaml", "yaml", "nginx gateway chat ollama pgbouncer postgres",
                  "Describe los seis servicios, su orden y sus volúmenes.", "Tú, con <code>docker compose up</code>.",
                  "<code>.env</code>, los scripts de la base, la configuración de Nginx y la web.",
                  "Un solo puerto publicado: <code>127.0.0.1:8021</code>.",
                  [("image: postgres:18.7", "Imágenes con versión fija. El volumen de PostgreSQL 18 se monta en <code>/var/lib/postgresql</code>."),
                   ("image: edoburu/pgbouncer", "<code>POOL_MODE: transaction</code>: una conexión real se presta solo mientras dura la transacción. <code>MAX_PREPARED_STATEMENTS</code> deja que el driver de Java use sentencias preparadas en ese modo " + DOC + "."),
                   ("image: ollama/ollama", "<code>OLLAMA_NUM_PARALLEL=2</code>: dos generaciones a la vez " + DOC + ". Una es la de la persona y otra puede ser un título o un resumen. <code>KEEP_ALIVE</code> deja el modelo en memoria entre mensajes."),
                   ("build: ./chat", "La contraseña de aplicación y la del dueño son distintas: la segunda solo la usa Flyway."),
                   ('test: ["CMD", "bash", "-c"', "La imagen <code>jre-noble</code> de Temurin no trae <code>curl</code>. Abrir el puerto con <code>/dev/tcp</code> de bash alcanza para saber que la aplicación arrancó."),
                   ('- "127.0.0.1:8021:80"', "La única puerta, y solo para tu máquina.")]))
    s = Svg("fa21img", "La imagen de cada servicio Java se construye en dos etapas",
            "Una etapa con Maven y el JDK compila; la final solo lleva el JRE y el jar, y corre con un usuario sin privilegios.", 770, 100)
    s.box(10, 20, 220, 56, "etapa build", "Maven + JDK 25")
    s.box(290, 20, 180, 56, "app.jar", "lo único que se copia", cls="dg-box--em")
    s.box(530, 20, 230, 56, "imagen final", "JRE 25, usuario 1000")
    s.line("M230 48 H288")
    s.line("M470 48 H528")
    o.append(figure(s.render(), "El JDK, Maven y el código fuente no llegan a la imagen que corre."))
    o.append(walk("gateway/Dockerfile", "dockerfile", "gateway chat", "Compila y empaqueta. <code>chat/Dockerfile</code> es idéntico: crea los dos.",
                  "<code>docker compose build</code>.", "<code>pom.xml</code> y <code>src/</code>.", "Una imagen con el jar.",
                  [("COPY pom.xml .", "Las dependencias van en su propia capa: mientras el pom no cambie, no se vuelven a descargar."),
                   ("FROM eclipse-temurin", "La etapa final no tiene Maven. <code>USER 1000</code>: el proceso no es root.")]))
    return "".join(o)
