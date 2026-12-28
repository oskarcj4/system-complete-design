# A21, segunda parte: el paso a paso.
from a21_1 import *  # noqa: F403

J = "chat/src/main/java/lab/chat/"


def step(ident, n, title, fig, dec, files, after=""):
    return f'<h3 id="{ident}">{n}. {title}</h3>\n' + fig + dec + "".join(files) + after


def java(name, where, what, who, inp, out, marks=(), base=None, prefix="", full=True, shown=None):
    return walk(J + name, "java", where, what, who, inp, out, marks, base=base, prefix=prefix, full=full, shown=shown)


def paso_base():
    s = Svg("fa21er", "Las dos tablas y sus tres reglas",
            "conversations tiene título, resumen y summary_upto. messages apunta a una conversación y, si es respuesta, al mensaje que contesta. "
            "Un índice único impide repetir la clave de envío y otro impide dos respuestas en curso.", 770, 210)
    s.box(10, 30, 230, 60, "conversations", "title, summary, summary_upto", layer="db")
    s.box(330, 30, 200, 60, "messages", "role, content, status", layer="db")
    s.line("M330 60 H242")
    s.text(286, 52, "N a 1")
    s.line("M530 44 H575 V76 H532")
    s.text(585, 64, "reply_to", "dg-tiny", "start")
    s.rect(60, 130, 330, 46, "dg-warnbox")
    s.text(225, 150, "único (conversation_id, client_key)", "dg-small")
    s.text(225, 167, "el doble envío no entra")
    s.rect(410, 130, 340, 46, "dg-warnbox")
    s.text(580, 150, "único (conversation_id) si 'generating'", "dg-small")
    s.text(580, 167, "una respuesta a la vez")
    s.line("M390 92 L250 128", "dg-feedback")
    s.line("M460 92 L560 128", "dg-feedback")
    fig = figure(s.render(), "Las reglas viven en la base, así que valen también con varias réplicas de <code>chat</code>.")
    st = Svg("fa21st", "Estados de una respuesta", "Nace en generating y termina en complete, truncated, cancelled o error. Los cuatro finales no cambian.", 770, 200)
    st.box(20, 74, 160, 50, "generating", "nace así", cls="dg-box--em")
    for i, (name, why) in enumerate((("complete", "el modelo terminó"), ("truncated", "llegó a 512 tokens"), ("cancelled", "el cliente se fue"), ("error", "falló Ollama o el proceso"))):
        y = 6 + i * 48
        st.box(480, y, 140, 40, name, mono=True)
        st.text(635, y + 24, why, "dg-tiny", "start")
        st.line(f"M182 99 C 320 99, 340 {y + 20}, 478 {y + 20}")
    fig2 = figure(st.render(), "Solo se puede salir de <code>generating</code>, y una sola vez: todo <code>UPDATE</code> final lleva <code>WHERE status = 'generating'</code>.")
    dec = decide("Dos tablas planas. La respuesta existe desde antes de generarse, en estado <code>generating</code>, y eso permite ver, cerrar y contar lo que está en curso.",
                 "Un árbol de mensajes con ramas para editar y regenerar, como el de <a href=\"../modules/m20-producto-chatgpt.html#arbol\">M20</a>: aquí la conversación es una línea. Y guardar la respuesta solo al final, que no deja rastro si el proceso muere.",
                 "Un proceso que muere deja la fila en <code>generating</code> y el índice único bloquea la conversación. El paso 5 agrega el barrido que la cierra.")
    files = [
        walk(".gitignore", "bash", "chat", "Deja fuera de git los secretos y lo compilado.", "git.", "Nada.", "Un repositorio sin contraseñas."),
        walk(".gitattributes", "bash", "chat postgres nginx", "Fuerza fin de línea LF en lo que leen los contenedores.", "git, al clonar en Windows.", "Nada.", "Scripts que Linux ejecuta."),
        walk(".env.example", "bash", "chat postgres ollama", "Plantilla de variables, sin secretos.", "Tú: la copias a <code>.env</code>.", "Nada.", "Dos contraseñas y el nombre del modelo."),
        walk("db/init/10-roles.sh", "bash", "postgres", "Crea el rol de la aplicación y sus permisos.", "La imagen de PostgreSQL, la primera vez.",
             "<code>CHAT_APP_PASSWORD</code>.", "El rol <code>chat_app</code>.",
             [("psql -v ON_ERROR_STOP", "La contraseña entra como variable de <code>psql</code> (<code>:'pw'</code>) y no pegada en el SQL: una comilla en ella no rompe nada."),
              ("ALTER DEFAULT PRIVILEGES", "Las tablas todavía no existen. Esto da permisos a las que <code>chat</code> cree después. No hay <code>DELETE</code>: la aplicación nunca borra.")]),
        walk("chat/src/main/resources/db/migration/V1__chat.sql", "sql", "postgres chat", "Las tablas, los índices y las reglas.",
             "Flyway, al arrancar <code>chat</code>.", "Una base vacía.", "<code>conversations</code> y <code>messages</code>.",
             [("summary_upto bigint", "Marca hasta dónde llega el resumen. Todo mensaje con id mayor todavía puede entrar entero al contexto."),
              ("status            text", "Los cinco estados de la figura. La base rechaza cualquier otro."),
              ("CREATE UNIQUE INDEX messages_client_key", "Índice parcial: solo cuenta las filas con clave, es decir, las preguntas."),
              ("CREATE UNIQUE INDEX messages_one_generating", "Otro índice parcial: a lo sumo una fila en <code>generating</code> por conversación.")]),
    ]
    return step("paso-tablas", 1, "Las tablas y el rol", fig + fig2, dec, files)


def paso_modelo():
    s = Svg("fa21mod", "Qué ocupa memoria al usar el modelo", "Los pesos del modelo, el contexto de las dos plazas en paralelo y el resto del proceso de Ollama.", 770, 120)
    s.box(10, 30, 330, 56, "pesos q4_K_M", "398 MB en disco", layer="gpu")
    s.box(360, 30, 120, 56, "plaza 1", "2 048 tokens", cls="dg-box--em")
    s.box(490, 30, 120, 56, "plaza 2", "2 048 tokens", cls="dg-box--em")
    s.box(630, 30, 130, 56, "runtime", "lo de Ollama")
    s.text(485, 108, "cada plaza en paralelo reserva su propio contexto", "dg-small")
    fig = figure(s.render(), "Subir <code>OLLAMA_NUM_PARALLEL</code> o <code>num-ctx</code> cuesta memoria aunque nadie lo use. El ancho de las cajas no está a escala.")
    dec = decide("<code>qwen2.5:0.5b</code>: 0.5 mil millones de parámetros, cuantizado a q4_K_M, 397&#8239;807&#8239;936 bytes de pesos " + DOC + ". Corre en CPU. La ventana se fija en 2&#8239;048 tokens desde la aplicación, no en el valor que traiga Ollama.",
                 "Un modelo mayor: responde mejor y tarda más en cada prueba. Cambiarlo es editar <code>CHAT_MODEL</code> en <code>.env</code> y descargarlo.",
                 "Si el prompt no cabe en <code>num-ctx</code>, Ollama puede recortarlo sin devolver un error. Por eso la aplicación hace su propia cuenta (paso 4) y no confía en eso.")
    files = [
        walk("chat/src/main/resources/application.yaml", "yaml", "chat", "La configuración del servicio.", "Spring Boot al arrancar.",
             "Variables de entorno de compose.", "Datasource, Flyway, Ollama y las propiedades <code>chat.*</code>.",
             [("threads:", "Cada request de Tomcat en un hilo virtual."),
              ("maximum-pool-size: 4", "Pequeño a propósito: si algo retiene una conexión durante la generación, se nota enseguida."),
              ("url: jdbc:postgresql://postgres:5432/chat", "Flyway se salta PgBouncer y entra como dueño."),
              ("max-attempts: 2", "Dos intentos. Con diez, el valor por defecto " + DOC + ", un Ollama caído se traduce en una espera muy larga."),
              ("num-ctx: 2048", "La ventana y el tope de respuesta que se le piden a Ollama en cada llamada."),
              ("heartbeat: 2s", "Cada cuánto se escribe el latido, cuánto se aguanta sin tokens y a partir de cuándo una respuesta se da por abandonada.")]),
        java("ChatApplication.java", "chat", "Arranca el servicio.", "Java.", "La configuración.", "La aplicación, con tareas programadas activadas."),
        java("ChatProps.java", "chat", "Las propiedades <code>chat.*</code> con tipos.", "Los pasos 4 y 5.", "<code>application.yaml</code>.", "El presupuesto de entrada: 1&#8239;436 tokens."),
    ]
    after = callout("try", "Pruébalo ahora", code("bash", 'cp .env.example .env   # opcional: sin .env valen las mismas contraseñas de laboratorio\ndocker compose up -d postgres pgbouncer ollama\ndocker compose exec ollama ollama pull qwen2.5:0.5b\ndocker compose ps') + "<p>Los tres servicios deben aparecer como <code>healthy</code>. La descarga del modelo queda en el volumen <code>ollama-modelos</code> y no se repite.</p>")
    return step("paso-modelo", 2, "El modelo, la base y la configuración", fig, dec, files, after)


def paso_store():
    fig = seqfig("fa21tx", "La primera transacción del turno",
                 "Chat inserta la pregunta con ON CONFLICT, inserta la respuesta pendiente y confirma. Si la segunda inserción no entra, deshace todo y contesta que está ocupado.",
                 [("api", "chat"), ("db", "PostgreSQL")],
                 [("api", "db", "BEGIN", "req"), ("api", "db", "INSERT pregunta (ON CONFLICT)", "req"), ("db", "api", "id de la pregunta", "res"),
                  ("api", "db", "INSERT pendiente (ON CONFLICT)", "req"), ("db", "api", "id de la respuesta", "res"), ("api", "db", "COMMIT", "req")],
                 "Seis mensajes, y ninguno espera al modelo.")
    dec = decide("Todo el SQL en una clase, con <code>JdbcClient</code>. Las dos escrituras del turno son transacciones separadas y cortas, con <code>TransactionTemplate</code> para que se vea dónde empiezan y terminan.",
                 "<code>@Transactional</code> sobre el método que genera: se lee bien y retiene la conexión durante toda la generación. También <code>SELECT … FOR UPDATE</code> sobre la conversación, que tiene el mismo problema.",
                 "Con <code>ON CONFLICT DO NOTHING</code>, «no insertó» tiene dos causas distintas. Cada <code>INSERT</code> nombra su índice, así que se sabe cuál falló: clave repetida o conversación ocupada.")
    s = "store/"
    files = [
        java(s + "MessageRow.java", "chat postgres", "Una fila de <code>messages</code>.", "El store, la ventana y el controlador.", "Una fila.", "Un record."),
        java(s + "ConversationRow.java", "chat postgres", "Una fila de <code>conversations</code>.", "El store y el controlador.", "Una fila.", "Un record."),
        java(s + "BeginResult.java", "chat", "Los tres resultados posibles de abrir un turno.", "El controlador, con un <code>switch</code> que el compilador obliga a completar.", "Nada.", "Nuevo, repetido u ocupado."),
        java(s + "ConversationStore.java", "chat pgbouncer postgres", "Todo el SQL del chat.", "El controlador, la generación y las tareas de fondo.",
             "Ids y texto.", "Filas, o si la escritura condicional ganó.",
             [("public BeginResult begin", "La transacción 1. Termina al salir de <code>tx.execute</code>."),
              ("status.setRollbackOnly()", "Si ya hay una respuesta en curso, la pregunta recién insertada se deshace: no queda una pregunta sin respuesta."),
              ("private BeginResult duplicate", "Corre en la misma transacción. Bajo <i>read committed</i>, cada sentencia ve lo confirmado hasta ese momento, así que encuentra lo que guardó el otro."),
              ("public void flush", "Guardado parcial. Si la respuesta ya se cerró, el <code>WHERE</code> no toca nada."),
              ("public boolean finish", "La transacción 2. El que llega segundo recibe <code>false</code>."),
              ("public int sweep", "Cierra las respuestas cuyo proceso dejó de dar señales."),
              ("public boolean saveSummary", "Escritura condicional sobre <code>summary_upto</code>, una forma de <dfn data-term=\"lock-optimista\">lock optimista</dfn>.")]),
    ]
    return step("paso-store", 3, "Guardar el turno sin retener la conexión", fig, dec, files)


def paso_ventana():
    s = Svg("fa21win", "La ventana deslizante con resumen",
            "De los seis pares de la conversación, los dos primeros ya están en el resumen, el tercero no entra y los tres últimos viajan enteros junto a la pregunta.", 770, 190)
    s.text(10, 20, "en la base", "dg-group", "start")
    for i in range(6):
        cls = "dg-box" if i < 2 else ("dg-warnbox" if i == 2 else "dg-ok")
        s.rect(10 + i * 105, 30, 95, 36, cls)
        s.text(57 + i * 105, 53, f"par {i + 1}", "dg-small")
    s.text(112, 84, "ya resumidos")
    s.text(267, 84, "no entró: a resumir")
    s.text(477, 84, "entran enteros")
    s.text(10, 116, "lo que recibe el modelo", "dg-group", "start")
    for x, w, t in ((10, 250, "sistema + resumen de 1 y 2"), (270, 90, "par 4"), (370, 90, "par 5"), (470, 90, "par 6"), (570, 140, "pregunta nueva")):
        s.rect(x, 126, w, 40, "dg-box")
        s.text(x + w / 2, 150, t, "dg-small")
    fig = figure(s.render(), "Se recorre del par más nuevo al más viejo y se corta en el primero que no entra, para que lo que viaja sea un tramo continuo.")
    dec = decide("<dfn data-term=\"context-window\">Ventana</dfn> deslizante por pares, más un resumen de lo que salió. Los tokens se estiman como caracteres entre cuatro, más cuatro por mensaje. Es una aproximación, no el tokenizador del modelo (<a href=\"../modules/m16-context-windows.html#estrategias\">M16</a>).",
                 "Cortar por número de turnos (diez pares pueden ser 200 tokens o 5&#8239;000) y mandar solo el resumen, que pierde los detalles recientes.",
                 "En el turno en que un par sale de la ventana, el resumen todavía no lo incluye: se actualiza después de responder. Durante ese turno el modelo no lo ve.")
    ex = ('<p>La cuenta del peor caso: un resumen de 1&#8239;200 caracteres son unos 300 tokens, una pregunta de 2&#8239;000 son 504 y el prompt de sistema con su encabezado, menos de 50. Quedan 1&#8239;436 − 854 = 582 tokens para pares enteros. La regla del margen existe porque la estimación puede quedarse corta.</p>\n')
    c = "context/"
    files = [
        java(c + "Exchange.java", "chat", "Una pregunta con su respuesta.", "La ventana y el resumen.", "Dos filas.", "Un par indivisible."),
        java(c + "Window.java", "chat ollama", "El resultado de armar la ventana.", "La generación y el resumen.", "Nada.", "Mensajes, pares descartados y estimación."),
        java(c + "ContextBuilder.java", "chat ollama", "Arma el prompt. Es una función pura.", "La generación y el resumen.",
             "Filas, resumen y presupuesto.", "Una <code>Window</code>.",
             [("public static int estimate", "La estimación. Un solo lugar para cambiarla."),
              ("public static List<Exchange> exchanges", "Una respuesta vacía (falló antes del primer token) se descarta con su pregunta. Así nunca van dos preguntas seguidas."),
              ("public static Window build", "El resumen va dentro del mensaje de sistema."),
              ("while (oldest > 0)", "Del más nuevo al más viejo, hasta que uno no entra."),
              ("return new Window(messages", "<code>dropped</code> son los que quedaron fuera y aún no se resumieron.")]),
    ]
    return step("paso-ventana", 4, "La ventana de contexto", fig + ex, dec, files)


def paso_generar():
    s = Svg("fa21cancel", "La cadena de cancelación",
            "El navegador aborta; Nginx cierra hacia el gateway; el gateway cierra hacia chat; chat lo nota al escribir, cancela el Flux, se cierra la conexión con Ollama y el modelo deja de generar.", 770, 130)
    items = (("abort()", "navegador"), ("cierra", "Nginx"), ("cierra", "gateway"), ("falla write", "chat"), ("dispose()", "Flux"), ("deja de generar", "Ollama"))
    for i, (a, b) in enumerate(items):
        x = 6 + i * 128
        s.box(x, 30, 112, 56, a, b, cls="dg-box--em" if i == 3 else "dg-box")
        if i < 5:
            s.line(f"M{x + 114} 58 H{x + 126}")
    s.text(385, 116, "si un solo eslabón no propaga el cierre, el modelo sigue trabajando para nadie", "dg-small")
    fig = figure(s.render(), "La cancelación es una cadena. El eslabón delicado es <code>chat</code>: solo se entera al escribir.")
    fig2 = seqfig("fa21hb", "El latido descubre que el cliente se fue",
                  "Durante la generación chat escribe tokens y latidos. Cuando el cliente se va, la siguiente escritura falla, chat cancela y guarda lo que había.",
                  [("web", "cliente"), ("api", "chat"), ("llm", "Ollama"), ("db", "PostgreSQL")],
                  [("api", "web", ":latido", "res"), ("api", "db", "guardado parcial", "req"), ("cut", "el cliente se va"),
                   ("api", "web", "escribir: falla", "fail"), ("api", "llm", "cerrar la conexión", "req"), ("api", "db", "status = cancelled", "req")],
                  "El latido sirve para tres cosas: detectar la desconexión, mantener viva la conexión ante el <code>proxy_read_timeout</code> y marcar que la respuesta sigue en curso.")
    dec = decide("<code>SseEmitter</code> en Spring MVC, suscrito al <code>Flux</code> de Spring AI. Un latido cada 2&#8239;s. Lo parcial se guarda con estado <code>cancelled</code>. Cerrar la conexión con Ollama detiene la generación " + REF + ": compruébalo en los logs y con <code>docker stats</code>.",
                 "Devolver el <code>Flux</code> desde WebFlux, que obliga a que JDBC no bloquee el hilo de red. Y dejar que la generación termine aunque nadie mire, que sirve para reanudar un stream (<a href=\"../modules/m17-api-streaming.html#reanudar\">M17</a>) y aquí solo gasta CPU.",
                 "Tres hilos pueden querer cerrar la respuesta a la vez: el que lee tokens, el del latido y el que avisa Tomcat. Un <code>AtomicBoolean</code> y <code>synchronized</code> garantizan un solo final.")
    g = "gen/"
    files = [
        java(g + "Turn.java", "chat", "Los ids de la respuesta en curso.", "La generación.", "Ids.", "Un record."),
        java(g + "Generation.java", "chat ollama nginx", "Una respuesta en curso, de principio a fin.", "<code>GenerationService</code>.",
             "El <code>Flux</code> del modelo.", "Eventos SSE y la fila cerrada.",
             [("synchronized void start", "Se registran los avisos de Tomcat, se manda <code>start</code>, se programa el latido y recién entonces se suscribe."),
              (".timeout(idleTimeout)", "Si Ollama se queda mudo 90&#8239;s, se trata como un error."),
              ("private synchronized void onChunk", "Cada pedazo suma texto y se reenvía. El último trae los tokens contados por Ollama y el motivo de fin."),
              ("private synchronized void beat", "El comentario SSE. Si escribir falla, el cliente ya no está."),
              ("private synchronized void finish", "El único camino de salida: corta el modelo, para el latido, guarda y avisa.")]),
        java(g + "GenerationService.java", "chat ollama", "Arma la ventana y arranca la generación; también repite respuestas guardadas.", "El controlador.",
             "La conversación y el turno.", "Un <code>SseEmitter</code>.",
             [("public SseEmitter generate", "Lee el historial (una consulta corta), arma el prompt y llama a <code>model.stream</code>. El emitter se devuelve antes de que llegue el primer token."),
              ("public SseEmitter replay", "Un reenvío no vuelve a gastar modelo.")]),
        java(g + "Sweeper.java", "chat postgres", "Cierra respuestas abandonadas.", "Spring, cada 10&#8239;s.", "Filas en <code>generating</code> sin señal hace 30&#8239;s.", "Pasan a <code>error</code>."),
    ]
    return step("paso-generar", 5, "Generar, transmitir y cancelar", fig + fig2, dec, files)


def paso_api():
    s = Svg("fa21code", "Del resultado de abrir el turno al código HTTP",
            "Started genera y responde 200; Duplicate con respuesta terminada repite con 200; Duplicate en curso y Busy responden 409; la clave con otro texto responde 422.", 770, 210)
    s.box(10, 80, 130, 50, "begin()", "en la base", layer="db")
    for i, (a, b, c) in enumerate((("Started", "200: generar", "dg-ok"), ("Duplicate, terminada", "200: repetir lo guardado", "dg-ok"),
                                   ("Duplicate, en curso", "409 in_progress", "dg-warnbox"), ("Duplicate, otro texto", "422 key_reused", "dg-bad"),
                                   ("Busy", "409 generation_in_progress", "dg-warnbox"))):
        y = 6 + i * 40
        s.rect(260, y, 200, 32, "dg-box")
        s.text(360, y + 21, a, "dg-small")
        s.rect(520, y, 240, 32, c)
        s.text(640, y + 21, b, "dg-small")
        s.line(f"M140 105 C 200 105, 200 {y + 16}, 258 {y + 16}")
        s.line(f"M460 {y + 16} H518")
    fig = figure(s.render(), "La decisión se toma antes de abrir el stream, mientras todavía se puede responder con un código de error.")
    dec = decide("Los errores salen como <code>problem+json</code> antes de que empiece el stream. Una vez enviado el 200, un fallo solo puede viajar como evento <code>error</code> (<a href=\"../modules/m17-api-streaming.html#errores\">M17</a>).",
                 "Mandar todos los errores como eventos dentro de un 200: el cliente y los proxies no los distinguen de un éxito.",
                 "Declarar <code>produces = text/event-stream</code> en el método hace que el manejador de errores no pueda negociar JSON. Por eso el tipo se pone en la respuesta.")
    w = "web/"
    files = [
        java(w + "SendRequest.java", "chat", "El cuerpo del envío.", "El controlador.", "JSON.", "Texto de 1 a 2&#8239;000 caracteres."),
        java(w + "ApiException.java", "chat", "Un error con código HTTP y código propio.", "El controlador.", "Datos del error.", "Una excepción."),
        java(w + "ApiErrors.java", "chat gateway", "Convierte la excepción en <code>problem+json</code>.", "Spring MVC.", "<code>ApiException</code>.", "La respuesta de error."),
        java(w + "ConversationController.java", "chat gateway", "Los cuatro endpoints.", "El gateway.", "Requests HTTP.", "JSON o un stream.",
             [("ResponseEntity<SseEmitter> send", "La cabecera <code>Idempotency-Key</code> es obligatoria y tiene que ser un UUID."),
              ("case BeginResult.Duplicate", "Misma clave: se compara el texto y se mira en qué quedó."),
              ("return ResponseEntity.ok()", "El tipo <code>text/event-stream</code> es lo que hace que el gateway haga flush en cada pedazo.")]),
    ]
    return step("paso-api", 6, "La API y sus errores", fig, dec, files)


def paso_fondo():
    s = Svg("fa21bg", "Las tareas de fondo van después de la respuesta",
            "La respuesta ocupa una plaza de Ollama. Cuando termina, el título y el resumen se encolan y usan el modelo sin que nadie espere.", 770, 130)
    s.text(10, 40, "persona", "dg-small", "start")
    s.rect(100, 24, 260, 26, "dg-ok")
    s.text(230, 42, "respuesta en streaming", "dg-tiny")
    s.text(10, 90, "fondo", "dg-small", "start")
    s.rect(370, 74, 130, 26, "dg-box")
    s.text(435, 92, "título", "dg-tiny")
    s.rect(510, 74, 200, 26, "dg-box")
    s.text(610, 92, "resumen, si hace falta", "dg-tiny")
    s.line("M360 37 H365 V72", "dg-feedback")
    s.text(385, 122, "tiempo (sin escala)")
    fig = figure(s.render(), "Ninguna de las dos tareas le suma nada al tiempo al primer token de la respuesta que las provocó.")
    dec = decide("Una cola de un solo hilo en el mismo proceso. El título se escribe solo si no había (<code>WHERE title IS NULL</code>) y se limpia: el modelo chico no siempre obedece el formato.",
                 "Una cola con un broker, que sobrevive a un reinicio. Perder un título o un resumen no importa: la próxima respuesta los vuelve a intentar.",
                 "La cola en memoria no tiene tope. Con muchas personas, los resúmenes se atrasan y el modelo ve menos historia. La versión con hilos evita además encolar dos veces el mismo resumen.")
    g = "gen/"
    files = [
        java(g + "Housekeeping.java", "chat ollama postgres", "Las dos llamadas al modelo sin streaming.", "<code>BackgroundJobs</code>.",
             "El id de una conversación.", "Título o resumen guardados.",
             [("public void title", "Solo con el primer mensaje, y con tope de 60 caracteres."),
              ("public void summarize", "Reusa la ventana para saber qué quedó fuera. El resumen nuevo parte del anterior."),
              ("store.saveSummary", "Si otro actualizó el resumen mientras tanto, este se descarta."),
              ("static String clean", "Primera línea, sin comillas ni marcas. La salida del modelo nunca se usa tal cual.")]),
        java(g + "BackgroundJobs.java", "chat", "La cola de tareas de fondo.", "La generación, al terminar bien.", "El id.", "Las dos tareas, en orden."),
    ]
    return step("paso-fondo", 7, "Título y resumen en segundo plano", fig, dec, files)


def paso_puerta():
    fig = versus("fa21buf", "Qué pasa con y sin buffering en Nginx",
                 "Con proxy_buffering off cada token se reenvía apenas llega. Con el valor por defecto Nginx los junta y el navegador los recibe tarde y en bloque.",
                 ("proxy_buffering off", ["chat escribe «Hola»", "Nginx lo reenvía ya", "el navegador lo pinta"]),
                 ("proxy_buffering on (por defecto)", ["chat escribe «Hola»", "Nginx lo guarda en su buffer", "llega cuando se llena o al final"]),
                 "El servicio hace lo mismo en los dos casos. La diferencia está en el medio.")
    dec = decide("Nginx sirve la web y pasa <code>/api</code> al gateway sin acumular nada. El gateway escribe con flush las respuestas <code>text/event-stream</code> " + DOC + ". El <code>proxy_read_timeout</code> cuenta el tiempo entre dos lecturas, no la respuesta entera " + DOC + ", y el latido lo reinicia.",
                 "La cabecera <code>X-Accel-Buffering: no</code> desde la aplicación " + DOC + ", que también funciona pero esconde la decisión en el código. Y poner un tiempo límite de respuesta en el gateway, que cortaría los streams largos.",
                 "Cualquier pieza que se agregue delante (un balanceador, una CDN, una compresión) puede volver a acumular (<a href=\"../modules/m17-api-streaming.html#sse-infra\">M17</a>).")
    files = [
        walk("gateway/src/main/java/lab/gateway/GatewayApplication.java", "java", "gateway", "Arranca el gateway.", "Java.", "La configuración.", "El proxy."),
        walk("gateway/src/main/resources/application.yaml", "yaml", "gateway", "La ruta y el streaming.", "Spring Cloud Gateway.", "Requests de Nginx.", "Requests a <code>chat</code>.",
             [("- id: chat", "Todo <code>/api/**</code> va a <code>chat</code>, con la ruta sin cambios."),
              ("streaming-media-types:", "Se declara aunque ya venga por defecto, para que la decisión quede a la vista.")]),
        walk("nginx/nginx.conf", "nginx", "nginx", "La puerta de entrada.", "El navegador y los scripts.", "HTTP en el 8021.", "La web, o la request al gateway.",
             [("client_max_body_size", "Un cuerpo mayor se rechaza aquí, antes de llegar a Java."),
              ("add_header Content-Security-Policy", "La página solo carga sus propios archivos. Es la segunda defensa contra <dfn data-term=\"xss\">XSS</dfn>; la primera es <code>textContent</code> (<a href=\"../modules/m78-csp-cabeceras.html\">M78</a>)."),
              ('proxy_set_header Connection ""', "HTTP/1.1 hacia atrás, sin pedir que se cierre la conexión."),
              ("proxy_buffering off", "La línea de la que depende el streaming."),
              ("proxy_ignore_client_abort off", "El cierre del cliente sigue hacia atrás: es el segundo eslabón de la cancelación.")]),
    ]
    return step("paso-puerta", 8, "El gateway y Nginx sin buffering", fig, dec, files)


def paso_web():
    s = Svg("fa21web", "Cómo lee el navegador un stream de un POST",
            "Los bytes llegan en trozos que no coinciden con los eventos; se acumulan en un buffer y se cortan en cada línea en blanco.", 770, 160)
    s.text(10, 30, "trozos de red", "dg-small", "start")
    for x, w, t in ((140, 200, "event:token⏎data:{\"t\":\"Ho"), (350, 190, "la\"}⏎⏎event:tok"), (550, 200, "en⏎data:{…}⏎⏎")):
        s.rect(x, 14, w, 28, "dg-box")
        s.text(x + w / 2, 33, t, "dg-tiny dg-mono")
    s.line("M445 44 V66")
    s.rect(140, 68, 610, 28, "dg-box--em dg-box")
    s.text(445, 87, "buffer: se acumula y se corta en cada línea en blanco", "dg-small")
    s.line("M445 98 V118")
    for x, t in ((230, "evento 1 completo"), (470, "evento 2 completo")):
        s.rect(x, 120, 200, 30, "dg-ok")
        s.text(x + 100, 140, t, "dg-small")
    fig = figure(s.render(), "Un trozo puede partir un evento por la mitad. Sin el buffer, <code>JSON.parse</code> fallaría de vez en cuando.")
    dec = decide("JavaScript sin librerías: <code>fetch</code> con <code>ReadableStream</code>. La clave de idempotencia se genera por mensaje y se reutiliza si se reintenta el mismo texto. Todo se muestra con <code>textContent</code>.",
                 "<code>EventSource</code>, que reconecta solo pero solo hace <code>GET</code>. Y renderizar Markdown, que exige sanear HTML generado por un modelo (<a href=\"../modules/m17-api-streaming.html#seguridad-stream\">M17</a>).",
                 "Si la conexión se corta a mitad, la página no reanuda el stream: al abrir de nuevo la conversación se ve lo que se guardó.")
    files = [
        walk("web/index.html", "html", "navegador nginx", "La página.", "El navegador.", "Nada.", "La lista, los mensajes y el formulario."),
        walk("web/chat.css", "css", "navegador", "El aspecto.", "El navegador.", "Nada.", "Dos columnas y burbujas."),
        walk("web/app.js", "javascript", "navegador nginx", "Envía, lee el stream y cancela.", "La página.", "Clics y eventos SSE.", "Texto en pantalla.",
             [("function bubble", "<code>textContent</code> en todo lo que no escribiste tú."),
              ("async function* events", "El lector de SSE de la figura."),
              ("if (pending?.text !== text)", "Misma pregunta reintentada, misma clave."),
              ("signal: running.signal", "<code>abort()</code> cierra la conexión: es el botón Detener, sin endpoint aparte.")]),
    ]
    return step("paso-web", 9, "La página", fig, dec, files)


def paso_scripts():
    fig = chain("fa21scr", "Qué prueba cada script", "Tres scripts: enviar mira los tiempos de llegada, cortar prueba la cancelación y doble prueba la idempotencia.",
                [("enviar.sh", "tiempos de llegada", "dg-box"), ("cortar.sh", "cancelación", "dg-box"), ("doble.sh", "idempotencia", "dg-box")],
                "Los tres terminan consultando la base: lo que cuenta es lo que quedó guardado.")
    dec = decide("Scripts de bash con <code>curl -N</code>, que escribe cada pedazo apenas llega, y la hora delante de cada línea.",
                 "Probar solo en el navegador, donde el buffering y un modelo lento se ven igual.",
                 "Sin <code>-N</code>, curl también acumula y parece un problema del servidor.")
    files = [
        walk("scripts/lib.sh", "bash", "terminal nginx", "Funciones comunes.", "Los otros tres.", "Argumentos.", "Requests y una consulta a la base."),
        walk("scripts/enviar.sh", "bash", "terminal nginx postgres", "Un turno con la hora de cada línea.", "Tú.", "Un texto opcional.", "El stream y la tabla de estados."),
        walk("scripts/cortar.sh", "bash", "terminal nginx ollama postgres", "Un cliente que se va.", "Tú.", "Segundos (3 por defecto).", "Cómo quedó la respuesta."),
        walk("scripts/doble.sh", "bash", "terminal nginx postgres", "Dos envíos con la misma clave.", "Tú.", "Nada.", "Dos códigos HTTP y las filas."),
    ]
    after = callout("try", "Pruébalo ahora", code("bash", "docker compose up -d --build\ndocker compose ps\nbash scripts/enviar.sh") + "<p>Los seis servicios en <code>healthy</code>. Las líneas <code>event:token</code> deben tener horas distintas y crecientes, no todas la misma. Abre <code>http://127.0.0.1:8021</code> y conversa. Al final, <code>enviar.sh</code> muestra dos filas en <code>complete</code>.</p>")
    return step("paso-scripts", 10, "Los scripts y el primer arranque", fig, dec, files, after)


def pasos():
    return ('<h2 id="paso-a-paso">Paso a paso</h2>\n<p>Diez pasos, en orden. El código de <code>chat</code> compila recién al terminar el paso 7, porque la generación usa las tareas de fondo.</p>\n'
            + paso_base() + paso_modelo() + paso_store() + paso_ventana() + paso_generar() + paso_api() + paso_fondo() + paso_puerta() + paso_web() + paso_scripts())
