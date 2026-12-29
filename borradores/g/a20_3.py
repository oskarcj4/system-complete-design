from a20_com import *  # noqa: F401,F403

def vacia(cabeza, filas):
    return table(cabeza, [[f] + ['&#8239;'] * (len(cabeza) - 1) for f in filas])

def falla(n, titulo, provoca, pasa, importa, deshaz):
    return fail(n, titulo, provoca, pasa, importa, deshaz)

def parte3():
    s = '<h2 id="decisiones">Decisiones guiadas</h2>\n<p>Ocho decisiones del banco, con las opciones que parecían razonables.</p>\n<div data-exercise="a20-banco"></div>\n'

    s += '<h2 id="comprueba">Cómo comprobar que funciona</h2>\n'
    s += ('<p>En tres partes: las pruebas, que no usan ningún modelo; la línea de base en tu máquina; y las tres fallas provocadas.</p>\n'
          '<h3 id="comprueba-pruebas">Las pruebas</h3>\n<p>Un modelo real no sirve para probar tu código: es lento y contesta distinto en cada máquina. Las pruebas levantan un servidor HTTP del JDK que contesta como Ollama, con un guion que cambia en cada caso.</p>\n')
    s += flujo('a20f16', 'El Ollama falso', 'La prueba fija el guion, llama a la API con MockMvc, la API llama al servidor falso y la prueba comprueba la respuesta y lo que se envió.',
               [('Prueba', 'fija el guion'), ('MockMvc', 'llama a la API'), ('OllamaFalso', 'contesta NDJSON'), ('Aserciones', 'respuesta y pedido')], 16,
               'Prueban tu código, no el motor. Sin Docker, sin red y sin tokens.')
    s += w('java', T + 'OllamaFalso.java', 'Un servidor que habla como <code>/api/chat</code>.', 'Las pruebas.', 'Un guion.', 'Respuestas y el registro de lo recibido.', 'banco',
           ['Arrancar en un puerto libre.', 'Guardar cada pedido y ejecutar el guion.', 'Dos guiones hechos: responder bien y responder un error.'],
           [('package', []), ('/** Un servidor HTTP', [('interface Guion', 'Cada prueba decide qué pasa al otro lado.'), ('InetSocketAddress("127.0.0.1", 0)', 'Puerto 0: el sistema elige uno libre.'), ('newVirtualThreadPerTaskExecutor', 'Atiende varias peticiones a la vez, lo que hará falta en las pruebas con hilos.')]),
            ('    String url()', [('pedidos.clear', 'Cada prueba empieza limpia: el contexto de Spring se comparte.'), ('static void responderBien', 'Dos trozos y el final, con las duraciones en nanosegundos.')]),
            ('    static String trozo', [('static Guion error', 'Un estado y un cuerpo <code>{"error": …}</code>, como Ollama.')])])
    s += w('java', T + 'BancoTest.java', 'La base: aplicación completa apuntando al Ollama falso.', 'Las demás clases de prueba.', 'La URL del falso.', 'MockMvcTester listo.', 'banco',
           ['Plazo de 2 s.', 'Cambiar la URL de Ollama por la del falso.'],
           [('package', []), ('/** La base', [('banco.plazo=2s', 'Para no esperar 120 s en la prueba del plazo.'), ('@DynamicPropertySource', 'El puerto se conoce al arrancar; por eso la propiedad se registra en tiempo de ejecución.')])])
    s += w('java', T + 'GeneracionTest.java', 'La medición y lo que se manda al motor.', 'Maven.', 'El guion que responde bien.', 'Cinco pruebas.', 'banco',
           ['Comprobar la conversión de nanosegundos.', 'Comprobar las opciones enviadas.', 'Comprobar el identificador único.'],
           [('package', []), ('    @Test\n' if False else '    void mandaLosLimites', [('"\\"num_ctx\\":4096"', 'Lo que de verdad viaja por la red, no lo que crees que configuraste.')]),
            ('    void conSinCacheFalse', [('isEqualTo(ollama.pedidos.get(1))', 'Sin identificador, dos pedidos iguales son idénticos byte a byte.'), ('hasStatus(400)', 'La validación corta antes del motor.')])])
    s += w('java', T + 'FallosTest.java', 'Cada fallo del motor y su estado.', 'Maven.', 'Guiones de error.', 'Seis pruebas.', 'banco',
           ['Un guion por fallo.', 'Comprobar estado, tipo y cabeceras.'],
           [('package', []), ('    void unModeloQueNoEsta', [('var fin = new CountDownLatch', 'El falso se queda callado hasta que la prueba termina.'), ('void unStreamCortado', 'Un trozo y se corta: tiene que ser un fallo, no un éxito corto.')])])
    s += entero('java', T + 'EstadisticaTest.java', 'El percentil, a mano.', 'Maven.', 'Listas fijas.', 'Una prueba.', 'banco')
    s += code('bash', './mvnw verify')
    s += '<p>Todas tienen que pasar. Si cambias el generador y una prueba de fallos falla, mira primero si el tipo cambió: es el contrato con quien llama.</p>\n'

    s += '<h3 id="comprueba-base">La línea de base, en tu máquina</h3>\n'
    s += ('<p>Anota primero el hardware: procesador, núcleos, RAM y sistema. Sin eso, los números no se pueden comparar con nada. En Docker Desktop, mira cuántas CPU y cuánta memoria tiene asignadas la máquina virtual.</p>\n')
    s += vacia(['Prompt (párrafos)', 'Tokens de prompt', 'prefill (ms)', 'ttft (ms)', 'tok/s'], ['1', '10', '40', '80'])
    s += vacia(['Modelo', 'SIZE en ollama ps', 'carga en frío (ms)', 'ttft (ms)', 'tok/s'], ['0.5B q4_K_M', '0.5B q8_0', '1.5B q4_K_M', '1.5B q8_0'])
    s += vacia(['OLLAMA_NUM_PARALLEL', 'p50 de respuesta (ms)', 'p95 (ms)', 'duración total (s)', 'SIZE en ollama ps'], ['1', '2', '4'])
    s += ('<p>Qué comparar: cuánto del TTFT es carga y cuánto prefill; si q4_K_M escribe más rápido que q8_0 y cuánto de esa diferencia queda con el modelo de 1.5B; y si la duración total de la carga baja al subir el paralelismo o si solo se reparte distinto. No hay una respuesta correcta: hay la de tu máquina.</p>\n')

    s += '<h3 id="comprueba-fallas">Tres fallas provocadas</h3>\n'
    s += dos('a20f17', 'Sin memoria', 'El contenedor tiene un tope de 700 MB y el modelo pide más de 1.7 GB.',
             ['mem_limit: 700m', 'Modelo 1.5B q8_0', 'Pesos + KV: unos 1.76 GB'], ['500 del motor o proceso muerto', 'La API: 503 SIN_MEMORIA', 'El modelo chico sigue sirviendo'],
             'Lo que pides', 'Lo que debe pasar', 17, 'La cuenta del paso 8 dice de antemano que no entra.')
    s += falla(1, 'sin memoria', 'Baja el tope y pide el modelo grande: <code>OLLAMA_MEMORIA=700m docker compose up -d --wait ollama banco</code> y después <code>MODELO=qwen2.5:1.5b-instruct-q8_0 bash scripts/medir.sh</code>.',
               'Lo esperable es un 503 con <code>tipo</code> <code>SIN_MEMORIA</code>. Según cómo decida cargar el motor, también puede ocurrir que use el archivo desde disco y responda lentísimo (entonces verás <code>PLAZO</code>). Mira <code>docker compose logs ollama</code> y anota cuál te tocó.',
               'Un modelo que no entra no avisa al desplegar: falla con la primera petición.', 'Vuelve con <code>docker compose up -d --wait ollama banco</code> (usa el valor de <code>.env</code>).')
    s += figure(flow('a20f18', 'Cuándo se llena la cola', 'El modelo A está generando; las peticiones de B esperan que A termine; con cola de 1, una espera y las demás reciben 503.',
                    [('A generando', 'ocupa el único lugar'), ('B1', 'el planificador la toma'), ('B2', 'en la cola (1)'), ('B3, B4', '503')], 'queue'),
               '<b>Figura A20.18.</b> La cola de Ollama es para peticiones que esperan un <i>modelo</i>.')
    s += ('<p>Un detalle que la documentación no dice con estas palabras y se lee en el código del planificador <span class="badge badge--doc">Documentado</span> (<a href="https://github.com/ollama/ollama/blob/v0.40.26/server/sched.go">sched.go, v0.40.26</a>): una petición de un modelo <b>ya cargado</b> no pasa por esa cola; espera un hueco dentro del motor, sin ese tope. <code>OLLAMA_MAX_QUEUE</code> no te protege de cien personas pidiendo el mismo modelo. Esa protección la pone tu aplicación, con un plazo y un límite propio (<a href="#hilos">la versión con hilos</a>).</p>\n')
    s += falla(2, 'cola llena', 'Levanta con <code>OLLAMA_MAX_QUEUE=1 docker compose up -d --wait ollama banco</code>. Ocupa el motor con una respuesta larga y, sin esperarla, pide cuatro veces <i>otro</i> modelo:'
               + code('bash', 'source scripts/lib.sh\ngenerar qwen2.5:1.5b-instruct-q4_K_M "Escribe un cuento largo." 512 | fila &\nsleep 3\nfor i in 1 2 3 4; do generar qwen2.5:0.5b-instruct-q8_0 "Hola" 8 | fila & done\nwait'),
               'Alguna de las cuatro líneas dice <code>fallo COLA_LLENA</code>; las demás salen cuando termina la larga, con un <code>ttft</code> enorme. Cuántas de cada una depende del instante en que llegan. Si ninguna falla, la larga terminó antes: repite con un prompt que pida más texto.',
               'Un 503 rápido con <code>Retry-After</code> es mejor que una espera que nadie sabe cuánto dura.', 'Vuelve a levantar sin la variable.')
    s += dos('a20f19', 'El plazo vence', 'Con un plazo de 3 segundos, una respuesta de 512 tokens se cancela y libera la CPU.',
             ['BANCO_PLAZO=3s', 'maxTokens 512', 'Modelo de 1.5B'], ['504 PLAZO a los 3 s', 'La API cierra la conexión', 'Ollama deja de generar'],
             'Lo que pides', 'Lo que debe pasar', 19, 'Cancelar importa tanto como responder: sin eso la CPU sigue escribiendo para nadie.')
    s += falla(3, 'plazo vencido', '<code>BANCO_PLAZO=3s docker compose up -d --wait banco</code>, carga el modelo con una petición corta y pide 512 tokens al de 1.5B:'
               + code('bash', 'source scripts/lib.sh\ngenerar qwen2.5:1.5b-instruct-q4_K_M "Hola" 1 | fila\ngenerar qwen2.5:1.5b-instruct-q4_K_M "Escribe un cuento muy largo." 512 | fila\ngenerar qwen2.5:1.5b-instruct-q4_K_M "Hola" 8 | fila'),
               'La segunda dice <code>fallo PLAZO</code> a los 3&#8239;s y la tercera responde enseguida, porque el hueco quedó libre. Si la tercera tarda como si la larga siguiera, la cancelación no llegó al motor: míralo en <code>docker compose logs ollama</code>. En una máquina muy rápida 512 tokens pueden caber en 3&#8239;s: baja el plazo.',
               'El deadline protege al que llama y a todos los que esperan detrás.', 'Vuelve con <code>docker compose up -d --wait banco</code>.')

    s += '<h2 id="hilos">La versión con hilos</h2>\n'
    s += ('<p>La versión tradicional manda una generación y espera. Con eso mides la velocidad de <b>una</b> persona. Para medir cuántas aguanta la máquina hacen falta varias en vuelo, y ahí entra la concurrencia: <b>una tarea por generación en hilos virtuales</b>, un <code>Semaphore</code> que decide cuántas van a la vez y un plazo para la corrida entera. La teoría (hilos virtuales, locks, deadlock) corresponde a la guía AH "Hilos en Java", que todavía no está publicada.</p>\n')
    b, h = tiempo('a20f', [('En serie', [(0, 16, '1', 'gpu'), (16, 32, '2', 'gpu'), (32, 48, '3', 'gpu'), (48, 64, '4', 'gpu'), (64, 80, '5', 'gpu'), (80, 96, '6', 'gpu')]),
                           ('Semaphore(3)', [(0, 32, '1', 'service'), (32, 64, '4', 'service')]),
                           ('', [(0, 32, '2', 'service'), (32, 64, '5', 'service')]),
                           ('', [(0, 32, '3', 'service'), (32, 64, '6', 'service')])])
    s += fig('a20f20', 'En serie y con tres a la vez', 'Seis generaciones en fila, o en tres carriles de dos, donde cada una puede tardar más.', 770, h, b, 20,
             'Tres carriles. Que la corrida termine antes depende de que el motor tenga huecos (<code>OLLAMA_NUM_PARALLEL</code>): con uno solo, la fila se muda adentro de Ollama.')
    s += why('El límite de lo que va en vuelo lo pone el cliente, con un <code>Semaphore</code> creado por corrida.', 'Un pool fijo de hilos: mezcla cuántas tareas existen con cuántas generan. Con hilos virtuales, crear una por generación es barato y el permiso es explícito.',
             'Crear el semáforo como campo de un <code>@Service</code> lo compartiría entre corridas, y dos corridas se frenarían entre sí sin que se note en el resumen.')
    s += '<p>Cambian dos archivos; la prueba es nueva. El controlador y el resumen quedan igual. Se muestran bajo <code>hilos/</code> para no confundirlos con los de antes: van encima de los del mismo nombre en <code>src/</code>.</p>\n'
    s += w('java', 'hilos/src/main/java/lab/banco/banco/Corrida.java', 'Suma concurrencia y plazo de corrida.', 'El controlador.', 'JSON.', 'Un record.', 'banco cliente',
           ['Dos campos opcionales con valores por defecto.'],
           [('package', []), ('/** La misma', [('@Min(1) @Max(16) Integer concurrencia', 'Con tope: nadie pide mil generaciones a la vez.'), ('plazoTotalS == null', 'Diez minutos si no dices otra cosa.')])])
    s += w('java', 'hilos/src/main/java/lab/banco/banco/BancoService.java', 'Lanza las tareas, limita las que van en vuelo y junta los resultados.', 'El controlador.', 'Una Corrida.', 'Un Resumen.', 'banco ollama',
           ['Definir la tarea: tomar permiso, generar, devolver el permiso.', 'Lanzar todas y esperar con un plazo.', 'Recorrer los futuros en un solo hilo y contar.'],
           [('package', []), ('@Service', [('new Semaphore', 'Cuántas generaciones pueden estar en vuelo.'), ('permisos.acquire', 'El hilo virtual espera sin ocupar un hilo del sistema.'), ('} finally {', 'El permiso vuelve aunque la generación falle. Sin <code>finally</code>, cada fallo quita un carril y al final todo se detiene.')]),
            ('        List<Medicion> ok', [('try (var hilos', 'Al salir del bloque, el ejecutor espera a sus hilos: no quedan tareas sueltas.'), ('invokeAll', 'Lanza todas y, al vencer el plazo, cancela las que faltan.'), ('anotar(futuro', 'Las tareas no escriben en ninguna colección compartida: devuelven su valor.')]),
            ('    private static void anotar', [('isCancelled', 'La que no llegó a tiempo se cuenta aparte.'), ('e.getCause()', 'El fallo del generador llega envuelto en <code>ExecutionException</code>.')])])
    s += '<h3 id="hilos-fallas">Las fallas de concurrencia, provocadas</h3>\n'
    s += table(['Falla', 'Cómo se provoca', 'Qué la evita'], [
        ['Creer que hay paralelismo y no', '<code>CyclicBarrier(3)</code> en el falso: si las tres no llegan juntas, falla', 'una tarea por generación'],
        ['Pasar el límite', 'contar cuántas hay en vuelo a la vez', '<code>Semaphore</code>'],
        ['Desbordar la cola del motor', 'un falso que acepta 2 y contesta 503 al resto', 'contar el fallo y seguir'],
        ['Fuga de permisos (bloqueo)', 'seis errores con concurrencia 2', '<code>release()</code> en <code>finally</code>'],
        ['Una corrida que no termina', 'un motor mudo y <code>plazoTotalS</code> de 1&#8239;s', '<code>invokeAll</code> con plazo'],
    ])
    s += figure(flow('a20f21', 'Qué pasa al vencer el plazo de la corrida', 'invokeAll interrumpe las tareas; la que genera cancela la suscripción y cierra la conexión; la que se cancela mientras esperaba permiso sale sin pedir.',
                    [('Vence el plazo', 'invokeAll'), ('interrupt()', 'a cada tarea'), ('Generando', 'cierra la conexión'), ('Esperando', 'sale sin pedir')], 'service'),
               '<b>Figura A20.21.</b> La interrupción recorre todo el camino hasta el motor. Las tareas se cancelan de a una: alguna que esperaba puede tomar un permiso recién devuelto antes de que le toque, empezar a pedir y cortarse enseguida.')
    s += w('java', 'hilos/src/test/java/lab/banco/HilosTest.java', 'Las cinco fallas con JUnit.', 'Maven.', 'Guiones con barreras y contadores.', 'Cinco pruebas.', 'banco',
           ['Cada prueba tiene un timeout: un bloqueo es un rojo, no una espera.', 'Una barrera obliga a que las peticiones coincidan.'],
           [('package', []), ('/** Las fallas', [('new CyclicBarrier(3)', 'El falso no contesta hasta tener tres peticiones a la vez.'), ('accumulateAndGet', 'Guarda el máximo de peticiones simultáneas que vio el servidor.')]),
            ('    void unMotorConColaCorta', [('libres.getAndDecrement', 'Simula un motor que solo acepta dos.'), ('llegaronTodas.await', 'Ninguna responde hasta que llegaron las cinco.')]),
            ('    void cadaPermiso', [('OllamaFalso.error(500', 'Todas fallan; las seis tienen que terminar igual.'), ('$.fallos.CANCELADA', 'Las cuatro quedan canceladas, las que generaban y las que esperaban.')])], mostrar=T + 'HilosTest.java')
    s += '<p>Copia los dos archivos de <code>hilos/src/</code> sobre <code>src/</code>, agrega la prueba y corre <code>./mvnw verify</code>: las pruebas anteriores siguen pasando y se suman cinco. La del banco que cuenta fallos no cambia, porque sin <code>concurrencia</code> la corrida es de a una.</p>\n'
    s += '<h3 id="hilos-comparacion">Las dos versiones, lado a lado</h3>\n'
    s += table(['', 'En serie', 'Con hilos'], [
        ['Qué mide', 'la velocidad de una petición', 'el throughput y la latencia con N en vuelo'],
        ['Duración', 'la suma de todas', 'depende de los huecos del motor'],
        ['Si el motor no responde', 'espera un plazo por cada una', 'un plazo global corta todo'],
        ['Complejidad', 'un bucle', 'permisos, interrupción y futuros'],
    ])
    s += try_("curl -sS -H 'Content-Type: application/json' localhost:8080/api/banco -d '{\"modelo\":\"qwen2.5:0.5b-instruct-q4_K_M\",\n  \"prompt\":\"Explica qué es una cola.\",\"maxTokens\":64,\"repeticiones\":8,\"concurrencia\":4}' | jq",
              'Un resumen con <code>terminadas: 8</code>. Corre lo mismo con <code>concurrencia</code> 1 y 4, con <code>OLLAMA_NUM_PARALLEL</code> 1 y 4: cuatro combinaciones. Compara <code>duracionMs</code>, <code>ttftP95Ms</code> y <code>tokensPorSegundoTotal</code>.')

    s += repo_box('a20', 'Sube el proyecto a un repositorio propio, por ejemplo <code>a20-inferencia-cpu</code>, y pega aquí el enlace.', [
        ('verify', 'Las pruebas pasan con <code>./mvnw verify</code>.'),
        ('hardware', 'Anotaste tu hardware al lado de las tablas.'),
        ('prefill', 'Viste crecer el prefill con el prompt, y casi desaparecer en la segunda pasada con caché.'),
        ('cuant', 'Llenaste la tabla de las cuatro variantes y la comparaste con la memoria calculada.'),
        ('paralelo', 'Corriste la carga con paralelismo 1, 2 y 4.'),
        ('frio', 'Mediste la carga en frío y en caliente.'),
        ('fallas', 'Provocaste la falta de memoria, la cola llena y el plazo, y anotaste lo que viste.'),
        ('hilos', 'Las pruebas de hilos pasan y corriste las cuatro combinaciones de concurrencia.'),
    ])
    s += connect([
        ('Con A14, observar', 'El banco es una API como cualquiera: con el agente de OpenTelemetry de A14, cada generación es un trace y el TTFT puede ser un histograma. Las etiquetas por modelo son pocas; por usuario o por prompt, no.'),
        ('Con A10, resiliencia', 'El plazo y la cola llena son el caso de A10: un circuit breaker alrededor del generador evita seguir pidiendo a un motor caído.'),
        ('Con A01, detrás de Nginx', 'Si publicas la API, ponla detrás de A01 con <code>limit_req</code>. Ollama nunca se publica.'),
        ('En el curso', f'<a href="{"../modules/m12-llm-por-dentro.html#metricas"}">M12. Métricas</a>, <a href="../modules/m13-gpus.html#sizing">M13. Sizing</a>, <a href="../modules/m14-cuantizacion.html#impacto">M14. Impacto de cuantizar</a> y <a href="../modules/m15-motores-inferencia.html#batching">M15. Batching</a>.'),
    ])
    return s
