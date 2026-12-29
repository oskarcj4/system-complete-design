# A21, tercera parte: decisiones, comprobación, hilos, repositorio y conexiones.
from a21_1 import *  # noqa: F403

J = "chat/src/main/java/lab/chat/"
T = "chat/src/test/java/lab/chat/"
HILOS = SRC / "hilos"


def sql(q):
    return 'docker compose exec -T postgres psql -U chat -d chat -c \\\n  "' + q + '"'


def comprueba():
    o = ['<h2 id="decisiones">Decisiones guiadas</h2>\n<p>Ocho decisiones sobre este mismo chat. Respóndelas antes de provocar las fallas.</p>\n<div data-exercise="a21-chat"></div>\n',
         '<h2 id="comprueba">Cómo comprobar que funciona</h2>\n<h3 id="comprueba-pruebas">Las pruebas</h3>\n']
    s = Svg("fa21test", "Qué es real y qué es de mentira en las pruebas",
            "La aplicación y PostgreSQL son reales; el modelo se reemplaza por uno que sigue un guion, sin red.", 770, 110)
    s.box(10, 30, 170, 50, "prueba", "HttpClient de Java")
    s.box(240, 30, 170, 50, "chat", "real, puerto al azar", layer="service")
    s.box(480, 6, 270, 44, "PostgreSQL 18", "real, en Testcontainers", layer="db")
    s.box(480, 60, 270, 44, "ScriptedModel", "de mentira, sigue un guion", cls="dg-warnbox")
    s.line("M180 55 H238")
    s.line("M410 46 L478 28")
    s.line("M410 64 L478 82")
    o.append(figure(s.render(), "Con un modelo de mentira, la prueba decide cuándo llega cada token, cuándo se calla y cuándo falla. Con uno real no se puede."))
    o.append(walk(T + "TestcontainersConfig.java", "java", "pruebas postgres", "Levanta PostgreSQL para las pruebas.", "Las pruebas de Spring.", "Docker.", "Datasource y Flyway apuntando al contenedor."))
    o.append(walk(T + "ScriptedModel.java", "java", "pruebas ollama", "Un <code>ChatModel</code> con guion.", "<code>StreamingTest</code>.",
                  "El <code>Flux</code> que la prueba define.", "Respuestas, y la cuenta de cancelaciones.",
                  [("public Flux<ChatResponse> stream", "<code>doOnCancel</code> permite comprobar que la cancelación llegó hasta el modelo.")]))
    o.append(walk(T + "ContextBuilderTest.java", "java", "pruebas chat", "La ventana, sin base ni Spring.", "Maven.", "Pares de 36 caracteres: 13 tokens cada texto.", "Cuatro pruebas."))
    o.append(walk(T + "StreamingTest.java", "java", "pruebas chat postgres", "El turno de punta a punta dentro de <code>chat</code>.", "Maven.",
                  "Requests HTTP.", "Cuatro pruebas.",
                  [("void transmiteGuardaYRepite", "El camino normal, y el reenvío que no vuelve a llamar al modelo."),
                   ("void mientrasGeneraNoRetieneConexiones", "Con el modelo detenido a mitad, el pool no tiene conexiones activas y un segundo mensaje recibe 409."),
                   ("void siElClienteSeVaSeCancela", "Cierra el stream y espera a que el modelo vea la cancelación. Depende del latido: aquí es de 200&#8239;ms."),
                   ("void siElModeloFalla", "El 200 ya salió, así que el error viaja como evento.")]))
    o.append(callout("try", "Pruébalo ahora", code("bash", "cd chat && ./mvnw test") + "<p>Deben pasar las ocho pruebas. Necesitan Docker en marcha; no necesitan Ollama.</p>"))

    def falla(ident, title, fig, cmds, expect, why):
        return (f'<h3 id="{ident}">{title}</h3>\n' + fig + code("bash", cmds) + f"<p><b>Qué tiene que aparecer.</b> {expect}</p>\n<p><b>Por qué importa.</b> {why}</p>\n")

    o.append('<h3 id="comprueba-base">La línea de base</h3>\n<p>Antes de romper nada, anota para tu máquina cuánto tarda el primer token y cuánto la respuesta completa. Son las diferencias entre las horas que imprime <code>enviar.sh</code>. Córrelo tres veces; la primera incluye cargar el modelo.</p>\n')
    o.append(table(["Medida", "1.ª", "2.ª", "3.ª"], [["Hasta <code>event:start</code>", "", "", ""], ["Hasta el primer <code>event:token</code>", "", "", ""], ["Hasta <code>event:done</code>", "", "", ""], ["<code>completionTokens</code>", "", "", ""]]))

    o.append(falla("comprueba-buffering", "Falla 1: Nginx acumula la respuesta",
                   chain("fa21f1", "El punto donde se acumula", "Los tokens pasan por chat y gateway uno por uno y se detienen en Nginx.",
                         [("chat", "envía cada token", "dg-ok"), ("gateway", "hace flush", "dg-ok"), ("Nginx", "guarda en buffer", "dg-bad"), ("cliente", "espera", "dg-warnbox")],
                         "El culpable se encuentra preguntando en qué salto dejan de llegar de a uno."),
                   "sed -i 's/proxy_buffering off;/proxy_buffering on;/' nginx/nginx.conf\ndocker compose up -d --force-recreate nginx\nbash scripts/enviar.sh\n# y para volver:\nsed -i 's/proxy_buffering on;/proxy_buffering off;/' nginx/nginx.conf\ndocker compose up -d --force-recreate nginx",
                   "Las líneas <code>event:token</code> llegan en bloques o todas al final, con la misma hora. La respuesta en la base es igual de buena.",
                   "No hay ningún error en ningún log: solo un chat que parece lento."))

    o.append(falla("comprueba-cliente", "Falla 2: el cliente se va",
                   seqfig("fa21f2", "El cliente corta a los tres segundos", "curl abandona, chat lo nota en la siguiente escritura, cierra el modelo y guarda cancelled.",
                          [("web", "curl"), ("api", "chat"), ("llm", "Ollama")],
                          [("web", "api", "POST", "req"), ("api", "llm", "generar", "req"), ("cut", "--max-time 3"), ("api", "web", "latido: falla", "fail"), ("api", "llm", "cerrar", "req")],
                          "Entre el corte y el aviso pasa a lo sumo un latido, más lo que tarde en fallar la escritura."),
                   "bash scripts/cortar.sh 3\ndocker compose logs --tail 20 ollama\ndocker stats --no-stream",
                   "curl termina con el error 28 (tiempo agotado). La respuesta queda en <code>cancelled</code>: con texto si ya había tokens, con largo 0 si el modelo seguía leyendo el prompt. En el log de Ollama, la llamada a <code>/api/chat</code> termina poco después del corte, y la CPU del contenedor baja. Si sigue alta mucho rato, la cancelación no está llegando.",
                   "Cada respuesta abandonada que se sigue generando ocupa una de las dos plazas del modelo."))

    o.append(falla("comprueba-ollama", "Falla 3: Ollama caído",
                   chain("fa21f3", "Un fallo después del 200", "Chat responde 200 y start, y al no alcanzar Ollama envía un evento de error y guarda error.",
                         [("HTTP 200", "ya enviado", "dg-box"), ("event:start", "ids", "dg-box"), ("event:error", "model_unavailable", "dg-bad"), ("base", "status = error", "dg-warnbox")], "El código HTTP ya no puede cambiar: el fallo viaja dentro del stream."),
                   "docker compose stop ollama\nbash scripts/enviar.sh\ndocker compose start ollama",
                   "Un <code>event:start</code> y después <code>event:error</code> con <code>model_unavailable</code>. En la tabla, la respuesta en <code>error</code> con largo 0. La conversación acepta el siguiente mensaje sin intervención.",
                   "La pregunta no se pierde y la conversación no queda bloqueada."))

    o.append(falla("comprueba-doble", "Falla 4: el doble envío",
                   seqfig("fa21f4", "Dos envíos con la misma clave", "El primero abre el turno; el segundo choca con el índice único y recibe 409.",
                          [("web", "cliente"), ("api", "chat"), ("db", "PostgreSQL")],
                          [("web", "api", "POST clave K", "req"), ("web", "api", "POST clave K", "req"), ("api", "db", "INSERT K: entra", "req"),
                           ("api", "db", "INSERT K: nada que hacer", "fail"), ("api", "web", "200 stream", "res"), ("api", "web", "409 in_progress", "fail")],
                          "Cuál de los dos gana no está decidido; que gane solo uno, sí."),
                   "bash scripts/doble.sh",
                   "Un envío con 200 y el otro con 409, y exactamente dos filas: una pregunta y una respuesta.",
                   "Sin la clave, cada reintento de red sería una pregunta nueva y otra generación."))

    o.append(falla("comprueba-muerte", "Falla 5: el proceso muere a mitad",
                   chain("fa21f5", "La fila huérfana y el barrido", "La fila queda en generating, pasa el tiempo sin guardados parciales y el barrido la marca error.",
                         [("kill", "chat muere", "dg-bad"), ("generating", "fila huérfana", "dg-warnbox"), ("30 s", "sin señales", "dg-box"), ("error", "la cierra el barrido", "dg-ok")], "El tiempo sin guardados parciales es lo único que distingue una respuesta lenta de una abandonada."),
                   'bash scripts/enviar.sh "Escribe un cuento largo." &\nsleep 4\ndocker compose kill chat\n' + sql("SELECT id, status, updated_at FROM messages ORDER BY id DESC LIMIT 2") + "\ndocker compose up -d chat\nsleep 45\n" + sql("SELECT id, status, length(content) FROM messages ORDER BY id DESC LIMIT 2"),
                   "Primero <code>generating</code>. Después del arranque y del barrido, <code>error</code>, con el texto del último guardado parcial. El log de <code>chat</code> dice cuántas respuestas cerró.",
                   "Sin barrido, esa conversación respondería 409 para siempre."))

    s = Svg("fa21f6", "Estimación contra cuenta real de tokens", "Con cada turno el prompt estimado crece hasta el presupuesto; después se mantiene porque salen pares y crece el resumen.", 770, 170)
    s.line("M60 140 H750", "sim-axis", False)
    s.line("M60 140 V10", "sim-axis", False)
    s.line("M60 40 H750", "dg-feedback", False)
    s.text(750, 32, "presupuesto: 1 436", "dg-tiny", "end")
    s.line("M60 130 L160 105 L260 82 L360 60 L440 46 L500 66 L580 48 L660 68 L740 52", "dg-edge", False)
    s.text(405, 160, "turnos (dibujo ilustrativo, no una medición)")
    o.append(falla("comprueba-ventana", "La conversación que no entra",
                   figure(s.render(), "La forma esperada: sube hasta el presupuesto y después oscila. Tus números dependen del largo de cada turno."),
                   'bash scripts/enviar.sh "Me llamo Ada y mi número favorito es el 41."\n# copia el id que imprime y repite con preguntas largas unas diez veces:\nCONV=<id> bash scripts/enviar.sh "Explícame cómo funciona un tren, con detalle."\n' + sql("SELECT title, summary_upto, length(summary) AS resumen FROM conversations ORDER BY updated_at DESC LIMIT 1"),
                   "Después de varios turnos, <code>summary_upto</code> deja de ser 0 y el resumen tiene texto. El <code>promptTokens</code> de cada <code>done</code> no debería acercarse a 2&#8239;048: compáralo con 1&#8239;436. Pregunta por tu número favorito y mira si el resumen lo conservó; un modelo de este tamaño puede perderlo.",
                   "Si la estimación se queda corta, el margen se come y Ollama empieza a recortar sin avisar. Entonces hay que subir el margen o contar con el tokenizador."))
    return "".join(o)


def hilos():
    o = ['<h2 id="hilos">La versión con hilos</h2>\n<p>En el paso a paso, tres hilos tocan la misma respuesta (tokens, latido y avisos de Tomcat) y se ordenan con <code>synchronized</code> y un <code>AtomicBoolean</code>. Aquí se cambia la forma: <b>un solo escritor</b> por respuesta, un hilo virtual que recibe todo por una cola acotada. Además, las tareas de fondo pasan a hilos virtuales con un <code>Semaphore</code>. La teoría (carreras, deadlock, hilos virtuales) es tema de la guía AH «Hilos en Java», que todavía no está publicada.</p>\n']
    s = Svg("fa21actor", "Muchos productores, un escritor", "El Flux del modelo y los avisos de Tomcat ponen eventos en una cola acotada; un hilo virtual es el único que escribe al cliente y a la base.", 770, 170)
    s.box(10, 20, 170, 50, "Flux del modelo", "hilo de Reactor", layer="gpu")
    s.box(10, 100, 170, 50, "Tomcat", "onError, onTimeout", layer="service")
    s.box(250, 20, 200, 50, "cola de 64", "bloquea al que produce", layer="queue")
    s.box(520, 60, 110, 56, "escritor", "hilo virtual", cls="dg-box--em")
    s.box(670, 20, 90, 50, "cliente", None, layer="client")
    s.box(670, 106, 90, 50, "base", None, layer="db")
    s.line("M180 45 H248")
    s.line("M180 125 H575 V118", "dg-feedback")
    s.text(360, 118, "bandera volatile: el cliente se fue")
    s.line("M450 45 C 500 45, 490 88, 518 88")
    s.line("M630 74 L668 50")
    s.line("M630 102 L668 128")
    o.append(figure(s.render(), "El texto, el emitter y la fila tienen un solo dueño. El latido sale solo: es el tiempo máximo de espera sobre la cola."))
    o.append(callout("analogy", "Analogía", "<p>Una cocina con un solo pase: varios cocinan, pero una persona es la única que emplata y sale al salón. Si el pase se llena, los cocineros esperan.</p>"))
    o.append('<p>Las fallas de concurrencia que le tocan a este chat:</p>\n')
    o.append(table(["Carrera", "Qué pasaría", "Quién la resuelve", "Prueba"], [
        ["Dos envíos con la misma clave", "dos generaciones", "índice único", "10 hilos con <code>CountDownLatch</code>"],
        ["Dos mensajes distintos a la vez", "dos respuestas mezcladas", "índice único parcial", "10 hilos"],
        ["Terminar y cancelar juntos", "el texto parcial pisa al completo", "<code>WHERE status = 'generating'</code>", "<code>CyclicBarrier</code>, 20 veces"],
        ["Dos resúmenes del mismo punto", "uno borra al otro", "escritura condicional", "2 hilos"],
        ["Muchas tareas de fondo", "sin plaza para quien espera", "<code>Semaphore(1)</code>", "20 tareas"],
        ["Cliente lento", "memoria sin límite", "cola acotada", "se ve en la comparación"],
    ]))
    s = Svg("fa21race", "Terminar y cancelar a la vez", "Dos hilos hacen UPDATE sobre la misma fila; el primero la bloquea y cambia el estado, el segundo ya no cumple el WHERE.", 770, 120)
    s.box(10, 10, 220, 40, "hilo A: complete")
    s.box(10, 70, 220, 40, "hilo B: cancelled")
    s.box(320, 36, 180, 48, "fila generating", "un bloqueo de fila", layer="db")
    s.box(560, 10, 200, 40, "1 fila: ganó", cls="dg-ok")
    s.box(560, 70, 200, 40, "0 filas: no hace nada", cls="dg-warnbox")
    for d in ("M230 30 L318 52", "M230 90 L318 68", "M500 52 L558 30", "M500 68 L558 90"):
        s.line(d)
    o.append(figure(s.render(), "La base ordena las dos escrituras. No importa quién llegue primero: hay un solo final."))
    o.append('<p>Cambian dos archivos; el resto queda igual. Reemplaza:</p>\n')
    o.append(walk(J + "gen/Generation.java", "java", "chat ollama nginx", "La respuesta en curso con un solo escritor.", "<code>GenerationService</code>, sin cambios.",
                  "El <code>Flux</code> del modelo.", "Lo mismo que antes.",
                  [("private sealed interface Event", "Todo lo que puede pasarle a una respuesta, como tipos cerrados."),
                   ("private final BlockingQueue<Event> queue", "Acotada: es el <dfn data-term=\"backpressure\">backpressure</dfn>. Las dos banderas son lo único compartido, y son <code>volatile</code>."),
                   ("private void offer", "No usa <code>put</code>: si el escritor terminó, el productor tiene que poder salir. Así no hay un hilo colgado para siempre."),
                   ("private void write", "Pase lo que pase, el <code>finally</code> suelta el modelo y cierra la fila."),
                   ("private String consume", "Un bucle. <code>poll</code> con tiempo límite hace de reloj del latido.")],
                  base=HILOS, prefix="hilos-"))
    o.append(walk(J + "gen/BackgroundJobs.java", "java", "chat ollama", "Tareas de fondo en hilos virtuales, con dos límites.", "La generación, sin cambios.",
                  "El id.", "Las tareas, en paralelo pero de a una contra Ollama.",
                  [("private final Semaphore model", "Una sola llamada de fondo a la vez: la otra plaza queda libre para quien espera. <code>true</code> las atiende en orden."),
                   ("if (!running.add(name))", "Una tarea repetida para la misma conversación se descarta."),
                   ("if (!model.tryAcquire", "Con tiempo límite: ningún hilo espera para siempre.")],
                  base=HILOS, prefix="hilos-"))
    o.append("<p>Y agrega las pruebas:</p>\n")
    o.append(walk(T + "ConcurrencyTest.java", "java", "pruebas chat postgres", "Las carreras de la base, con hilos de verdad.", "Maven.", "N hilos a la vez.", "Una prueba por carrera.",
                  [("void diezEnviosConLaMismaClave", "Uno abre, nueve reciben lo guardado."),
                   ("@RepeatedTest(20)", "Una carrera que sale bien una vez no prueba nada."),
                   ("private static <T> List<T> together", "El <code>CountDownLatch</code> hace que todos salgan juntos, y cada <code>get</code> tiene tiempo límite para que un bloqueo falle en lugar de colgar.")],
                  base=HILOS, prefix="hilos-"))
    o.append(walk(T + "gen/BackgroundJobsTest.java", "java", "pruebas chat", "Los dos límites de las tareas de fondo.", "Maven.", "Tareas de mentira.", "Dos pruebas.", base=HILOS, prefix="hilos-"))
    o.append(callout("try", "Pruébalo ahora", code("bash", "cd chat && ./mvnw test\ncd .. && docker compose up -d --build chat\nbash scripts/enviar.sh && bash scripts/cortar.sh && bash scripts/doble.sh") + "<p>Las pruebas anteriores siguen pasando sin tocarlas, más las nuevas. Los tres scripts se comportan igual.</p>"))
    o.append('<h3 id="hilos-comparar">Las dos versiones, lado a lado</h3>\n')
    o.append(table(["", "Paso a paso", "Con hilos"], [
        ["Quién escribe al cliente", "tres hilos, por turnos", "uno"],
        ["Cómo se protege", "<code>synchronized</code> y <code>AtomicBoolean</code>", "cola y confinamiento"],
        ["Latido", "scheduler aparte de 2 hilos", "tiempo límite de <code>poll</code>"],
        ["Un guardado lento", "frena el latido de otras respuestas (2 hilos para todas)", "frena solo la suya"],
        ["Cliente lento", "Reactor acumula hasta su límite", "cola de 64 y el productor espera"],
        ["Tareas de fondo", "una cola sin tope", "sin repetidas y una a la vez"],
        ["Cuesta", "menos código", "más piezas que razonar"],
    ]))
    return "".join(o)


def cierre():
    checks = [("verify", "Las ocho pruebas pasan con <code>./mvnw test</code>."),
              ("stream", "Viste los tokens llegar con horas distintas por el puerto 8021."),
              ("buffer", "Con <code>proxy_buffering on</code> viste llegar la respuesta en bloque, y volviste a dejarlo apagado."),
              ("cancel", "Cortaste un cliente y comprobaste el estado <code>cancelled</code> y que Ollama dejó de trabajar."),
              ("caido", "Con Ollama detenido, recibiste <code>model_unavailable</code> y la conversación siguió usable."),
              ("doble", "El doble envío dio un 200, un 409 y dos filas."),
              ("barrido", "Mataste <code>chat</code> a mitad y el barrido cerró la fila."),
              ("ventana", "Viste crecer <code>summary_upto</code> y comparaste <code>promptTokens</code> con 1&#8239;436."),
              ("hilos", "Las pruebas de concurrencia pasan con la versión de un solo escritor.")]
    o = ['<h2 id="repositorio">Tu repositorio</h2>\n\n<div class="pj-repo" data-repo="a21">\n'
         '  <p class="pj-repo-head">Sube el proyecto a un repositorio propio, por ejemplo <code>a21-chat</code>, y pega aquí el enlace. <code>.env</code> no se sube. Agrega tu tabla de la línea de base.</p>\n  <ul class="pj-checks">\n'
         + "".join(f'    <li data-check="{k}">{v}</li>\n' for k, v in checks) + "  </ul>\n</div>\n"]
    o.append('<h2 id="conectar">Cómo conectar</h2>\n\n<p>Este proyecto funciona solo. Si quieres juntarlo con uno anterior:</p>\n')
    o.append(chain("fa21con", "Lo que se puede sumar", "Sesiones de A12, métricas de A14 y circuit breaker de A10 alrededor del chat.",
                   [("A12", "quién conversa", "dg-box"), ("A21", "este chat", "dg-box--em"), ("A10", "si Ollama falla", "dg-box"), ("A14", "qué está pasando", "dg-box")], "Cada guía aporta una pieza sin cambiar la idea del chat."))
    items = [("Con A09, colas", "a09-colas.html", "El título y el resumen son trabajo que puede esperar y que hoy se pierde al reiniciar. Publícalos en la cola de A09 y consúmelos aparte (<a href=\"../modules/m07-mensajeria.html\">M07</a>)."),
             ("Con A10, circuit breaker", "a10-circuit-breaker.html", "Con Ollama caído, cada mensaje espera a fallar. Un circuit breaker alrededor de <code>model.stream</code> contesta al instante y deja de insistir (<a href=\"../modules/m08-resiliencia.html\">M08</a>)."),
             ("Con A12, sesiones y CSRF", "a12-sesiones.html", "Aquí cualquiera ve cualquier conversación. Con la sesión de A12, agrega un dueño a <code>conversations</code> y filtra por él en cada consulta."),
             ("Con A14, observabilidad", "a14-observabilidad.html", "Mide el tiempo al primer token como un histograma y sigue un turno en un trace: se ve cuánto es base y cuánto es modelo (<a href=\"../modules/m11-observabilidad.html\">M11</a>).")]
    o.append('<ul class="pj-connect">\n' + "".join(
        f'  <li>\n    <p class="pj-connect-title">{t}</p>\n    <p>{d} Guía: <a href="{h}">{t.split(",")[0][4:]}</a>.</p>\n  </li>\n' for t, h, d in items) + "</ul>\n")
    return "".join(o)
