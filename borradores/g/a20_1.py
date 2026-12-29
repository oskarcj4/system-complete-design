from a20_com import *  # noqa: F401,F403

M12 = '../modules/m12-llm-por-dentro.html'

def arquitectura():
    f = 'a20arq'
    b = [box(20, 40, 150, 70, 'Tú y Gatling', 'curl, scripts', 'client', 'cliente'),
         box(260, 40, 170, 70, 'banco', 'Spring :8080', 'service', 'banco'),
         box(520, 40, 230, 70, 'ollama', ':11434', 'gpu', 'ollama'),
         box(520, 180, 230, 60, 'volumen modelos', '4 archivos GGUF', 'db', 'disco'),
         box(260, 180, 170, 60, 'modelos', 'ollama pull y sale', 'external', 'pull'),
         edge(f, 'M172 75 H256', label='HTTP', lx=214, ly=67),
         edge(f, 'M432 75 H516', label='NDJSON', lx=474, ly=67),
         edge(f, 'M635 178 V114', label='lee al cargar', lx=645, ly=150, anchor='start'),
         edge(f, 'M432 195 L516 112', label='pull', lx=462, ly=148, anchor='end'),
         '<rect class="dg-frame" x="246" y="16" width="518" height="240" rx="10"/>',
         text(756, 274, 'Docker Compose, puertos solo en 127.0.0.1', 'dg-tiny', 'end')]
    return fig(f, 'La arquitectura del banco', 'Los scripts y Gatling llaman a la API banco, que pide generaciones a Ollama. Ollama lee los modelos de un volumen que llena una tarea de una sola vez.',
               780, 290, ''.join(b), 1, 'Tres servicios en Compose. El cliente, fuera. La flecha que importa es la del medio: ahí está todo el tiempo.', arch=True)

def parte1():
    s = objectives([
        'Medir en tu computadora el <dfn data-term="ttft">TTFT</dfn>, los tokens por segundo y el <dfn data-term="throughput">throughput</dfn> de un modelo servido con Ollama.',
        'Separar el <dfn data-term="prefill">prefill</dfn> del <dfn data-term="decode">decode</dfn> sin que el caché de prefijo te engañe.',
        'Comparar el mismo modelo en q4_K_M y en q8_0, y calcular a mano la memoria que pide.',
        'Ver qué cambia con <code>OLLAMA_NUM_PARALLEL</code> y cuánto cuesta un arranque en frío.',
        'Convertir en respuestas HTTP claras las tres fallas del motor: sin memoria, cola llena y plazo vencido.',
    ])
    s += '<h2 id="excusa">La excusa</h2>\n'
    s += ('<p>Quieres poner un asistente en una máquina sin GPU: la tuya, o el servidor viejo de la oficina. Antes de escribir el chat (eso es el proyecto siguiente), alguien pregunta cuánto aguanta: ¿en cuánto tiempo aparece la primera palabra?, ¿cuántas personas a la vez?, ¿conviene el modelo más comprimido? '
          'Una respuesta de memoria no sirve, porque depende del procesador, de la memoria y del largo de los prompts. Construyes un banco de pruebas: una API chica en Spring Boot que pide generaciones a <b>Ollama</b> con <b>Spring AI</b>, cronometra cada una y repite el experimento las veces que haga falta.</p>\n'
          '<p>Va a ser lento, y eso es parte de la lección: los cuellos de botella que <a href="../modules/m13-gpus.html#roofline">M13</a> mide en una GPU aparecen igual, en una escala que puedes mirar.</p>\n')
    s += arquitectura()
    s += table(['#', 'De → a', 'Protocolo y formato', 'Ejemplo', 'Con qué permiso'], [
        ['1', 'Tú → banco', 'HTTP y JSON', '<code>POST /api/generar</code>', 'ninguno: solo escucha en 127.0.0.1'],
        ['2', 'banco → ollama', 'HTTP, respuesta en NDJSON (una línea JSON por trozo)', '<code>POST /api/chat</code>', 'ninguno: la API de Ollama no pide contraseña'],
        ['3', 'ollama → volumen', 'Archivo', 'el GGUF del modelo', 'el del contenedor'],
        ['4', 'modelos → ollama', 'HTTP', '<code>ollama pull</code>', 'sale a internet una vez, a registry.ollama.ai'],
    ])
    s += ('<p><b>Las fronteras.</b> Lo único que sale de tu máquina es la descarga de los modelos y de las imágenes. Los prompts no salen. Como Ollama no autentica a nadie, el puerto se publica en <code>127.0.0.1</code>: publicarlo en todas las interfaces le regala tu CPU a la red local.</p>\n')

    s += '<h2 id="antes">Antes de empezar</h2>\n'
    s += figure(plate('a20lam', 'Los términos del banco', 'Seis términos numerados: token, TTFT, prefill, decode, cuantización y arranque en frío.',
                      [('Token', 'trozo de texto'), ('TTFT', 'hasta la 1.ª palabra'), ('Prefill', 'leer el prompt'), ('Decode', 'escribir'), ('Cuantización', 'menos bits'), ('Arranque en frío', 'cargar el modelo')], 'gpu'),
                '<b>Lámina A20.A.</b> El vocabulario de los experimentos.')
    s += plate_key([
        ('Token', 'La unidad que el modelo lee y escribe: una palabra corta o un pedazo de una.', 'ae-fases', 'Las dos fases'),
        ('TTFT', 'Tiempo desde que pides hasta que llega el primer token.', 'ae-fases', 'Las dos fases'),
        ('Prefill', 'La pasada que lee todo el prompt de una vez.', 'ae-fases', 'Las dos fases'),
        ('Decode', 'La escritura de la respuesta, un token por vuelta.', 'ae-fases', 'Las dos fases'),
        ('Cuantización', 'Guardar cada peso con menos bits.', 'ae-memoria', 'Qué ocupa memoria'),
        ('Arranque en frío', 'La primera petición paga la carga del archivo a memoria.', 'ae-vida', 'La vida de un modelo'),
    ])
    s += '<h3 id="ae-instalar">Lo que necesitas instalado</h3>\n'
    s += table(['Herramienta', 'Para qué', 'Cómo comprobarlo'], [
        ['JDK 25 y el <i>wrapper</i> de Maven (<code>mvnw</code>)', 'compilar y probar', '<code>java -version</code>'],
        ['Docker con Compose', 'Ollama y la API', '<code>docker compose version</code>'],
        ['bash, curl y jq', 'los scripts (en Windows, Git Bash)', '<code>jq --version</code>'],
        ['Unos 8 GB de RAM libres y 10 GB de disco', 'la imagen de Ollama y los cuatro modelos', '<code>docker system df</code>'],
    ])
    s += '<h3 id="ae-fases">Las dos fases de una generación</h3>\n'
    s += analogy('Leer un expediente entero antes de contestar, y después dictar la respuesta palabra por palabra. Leer se hace de corrido; dictar no se puede adelantar.')
    s += (f'<p>Un modelo recibe <dfn data-term="token">tokens</dfn> y devuelve tokens. Primero hace el <b>prefill</b>: procesa el prompt entero en una pasada, y puede trabajar muchos tokens a la vez. Después hace el <b>decode</b>: produce un token, lo agrega a la entrada y vuelve a empezar. Son trabajos distintos, con límites distintos (<a href="{M12}#prefill-decode">M12. Prefill y decode</a>). Por eso el banco no da un solo número: da el TTFT, que manda el prefill, y los tokens por segundo, que manda el decode.</p>\n')
    b, h = tiempo('a20f', [('Prompt corto', [(0, 8, 'prefill', 'service'), (8, 78, 'decode: un token por vuelta', 'gpu')]),
                           ('Prompt largo', [(0, 24, 'prefill', 'service'), (24, 94, 'decode: un token por vuelta', 'gpu')])],
                  marcas=[(8, 'TTFT'), (24, 'TTFT')])
    s += fig('a20f2', 'Prefill y decode con prompt corto y largo', 'Con un prompt largo crece el prefill y el TTFT; el decode de la misma cantidad de tokens dura lo mismo.', 770, h, b, 2,
             'Alargar el prompt mueve el primer token. No acelera ni frena, en principio, la escritura.')
    s += '<h3 id="ae-memoria">Qué ocupa memoria</h3>\n'
    s += analogy('Una foto en alta calidad y la misma foto comprimida: la segunda pesa menos y casi no se nota, hasta que amplías.')
    s += (f'<p>Dos cosas, sobre todo. Los <b>pesos</b> del modelo, que Ollama guarda en un archivo <dfn data-term="gguf">GGUF</dfn>; la <dfn data-term="cuantizacion">cuantización</dfn> decide cuántos bits tiene cada uno (<a href="../modules/m14-cuantizacion.html#formatos">M14. Formatos</a>). Y el <dfn data-term="kv-cache">KV cache</dfn>, que guarda el trabajo ya hecho sobre cada token del contexto para no repetirlo (<a href="{M12}#kv-cache">M12. KV cache</a>). Los pesos se cargan una vez; el KV cache se reserva por cada petición en paralelo.</p>\n')
    b = [box(20, 20, 420, 60, 'Pesos (una vez)', 'q4_K_M o q8_0', 'gpu'),
         box(460, 20, 70, 60, 'KV 1', None, 'cache'), box(540, 20, 70, 60, 'KV 2', None, 'cache'), box(620, 20, 70, 60, 'KV n', None, 'cache'),
         text(575, 104, 'uno por petición en paralelo', 'dg-tiny', 'middle'), text(230, 104, 'no cambia con la concurrencia', 'dg-tiny', 'middle')]
    s += fig('a20f3', 'La memoria de un modelo cargado', 'Un bloque grande de pesos y, al lado, un KV cache por cada petición en paralelo.', 770, 120, ''.join(b), 3,
             'La cuantización achica el bloque grande; el paralelismo multiplica los chicos.')
    s += '<h3 id="ae-vida">La vida de un modelo en Ollama</h3>\n'
    s += analogy('Un horno: encenderlo tarda; después cada tanda sale rápido. Si lo apagas entre tandas, pagas el encendido cada vez.')
    s += ('<p>El modelo no está en memoria hasta que alguien lo pide. La primera petición espera la carga (el <dfn data-term="cold-start">arranque en frío</dfn>). Después queda cargado durante el <code>keep_alive</code>, que por defecto son 5 minutos desde la última petición <span class="badge badge--doc">Documentado</span> (<a href="https://docs.ollama.com/faq">FAQ de Ollama</a>).</p>\n')
    s += flujo('a20f4', 'La vida de un modelo', 'De disco a cargado con la primera petición, atendiendo, en espera durante keep_alive y de vuelta a disco.',
               [('En disco', 'no ocupa RAM'), ('Cargando', 'la petición espera'), ('Atendiendo', 'responde'), ('En espera', 'keep_alive: 5 min')], 4,
               'Cada petición nueva reinicia la espera. Al vencer, se descarga y la siguiente vuelve a pagar la carga.', 'gpu')

    s += '<h2 id="endpoints">Los endpoints</h2>\n'
    s += table(['Método y ruta', 'Qué hace', 'Respuestas'], [
        ['<code>POST /api/generar</code>', 'Una generación medida', '200, 400, 404, 502, 503, 504'],
        ['<code>POST /api/banco</code>', 'La misma generación repetida, con percentiles', '200, 400'],
        ['<code>GET /api/modelos</code>', 'Qué hay en disco y qué está en memoria', '200, 502'],
        ['<code>POST /api/modelos/descargar</code>', 'Saca un modelo de memoria', '204, 400, 502'],
        ['<code>GET /api/salud</code>', 'Para el healthcheck', '200'],
    ])
    s += ('<div class="endpoint">\n<div class="ep-head"><span class="ep-method" data-m="POST">POST</span><code class="ep-path">/api/generar</code></div>\n'
          '<p class="ep-desc">Pide una generación en streaming y devuelve lo medido junto con el texto.</p>\n<div class="ep-body">\n<p class="ep-sec">Request</p>\n'
          + code('json', '{\n  "modelo": "qwen2.5:0.5b-instruct-q4_K_M",\n  "prompt": "Explica qué es una cola en tres frases.",\n  "maxTokens": 64,\n  "keepAlive": "10m",\n  "sinCache": true\n}')
          + '<p class="ep-sec">Respuesta 200 (los números son un ejemplo de la forma, no una medición)</p>\n'
          + code('json', '{\n  "modelo": "qwen2.5:0.5b-instruct-q4_K_M",\n  "ttftMs": 0, "totalMs": 0, "cargaMs": 0,\n  "tokensPrompt": 0, "prefillMs": 0,\n  "tokensSalida": 0, "decodeMs": 0, "tokensPorSegundo": 0.0,\n  "motivoFin": "stop",\n  "texto": "…"\n}')
          + '<p class="ep-sec">Códigos de respuesta</p>\n<ul class="ep-responses">\n'
          '<li><span class="st st--2xx">200</span><span>Medición completa.</span></li>\n'
          '<li><span class="st st--4xx">400</span><span>Campos inválidos: no llega al motor.</span></li>\n'
          '<li><span class="st st--4xx">404</span><span><code>MODELO_NO_ESTA</code>: no está descargado.</span></li>\n'
          '<li><span class="st st--5xx">502</span><span><code>MOTOR</code>: Ollama falló o cortó el stream.</span></li>\n'
          '<li><span class="st st--5xx">503</span><span><code>COLA_LLENA</code> (con <code>Retry-After</code>), <code>SIN_MEMORIA</code> o <code>MOTOR_CAIDO</code>.</span></li>\n'
          '<li><span class="st st--5xx">504</span><span><code>PLAZO</code>: no terminó a tiempo.</span></li>\n</ul>\n</div>\n</div>\n')

    s += '<h2 id="dependencias">Dependencias</h2>\n'
    s += ('<p>Versiones verificadas el 28 de diciembre de 2026 en Maven Central, GitHub y Docker Hub. Spring AI 2.1.x pide Java 17 o más y <b>Spring Boot 4.2.x</b> <span class="badge badge--doc">Documentado</span> (<a href="https://docs.spring.io/spring-ai/reference/getting-started.html">Spring AI, Getting Started</a>): por eso este proyecto usa 4.2.1, aunque guías anteriores usen 4.1.</p>\n')
    s += table(['Pieza', 'Versión', 'Para qué'], [
        ['Java', '25', 'records e hilos virtuales'],
        ['Spring Boot', '4.2.1', 'la API y las pruebas'],
        ['Spring AI (<code>spring-ai-bom</code>)', '2.1.1', 'el cliente de Ollama y el streaming'],
        ['Ollama (<code>ollama/ollama</code>)', '0.40.26', 'el motor de inferencia'],
        ['Gatling y su plugin de Maven', '3.17.0 y 4.23.0', 'la carga concurrente'],
        ['<code>eclipse-temurin</code>', '25-jre', 'la imagen de la API'],
    ])
    s += w('xml', 'pom.xml', 'Declara Spring Boot, el BOM de Spring AI y cuatro dependencias.', 'Maven.', 'Nada.', 'El jar de la API.', 'banco',
           ['Heredar de Spring Boot.', 'Importar las versiones de Spring AI.', 'Pedir web, validación, Ollama y el soporte de pruebas.'],
           [('<?xml', [('<parent>', 'El <i>parent</i> fija las versiones de todo lo de Spring Boot.'), ('<spring-ai.version>', 'La versión de Spring AI se escribe una sola vez.')]),
            ('<dependencyManagement>', [('<dependencyManagement>', 'El BOM (lista de versiones compatibles) de Spring AI: las dependencias de abajo no llevan versión.')]),
            ('<dependencies>\n' if False else '  <dependencies>', [('spring-boot-starter-webmvc</artifactId>', 'La API, con un hilo virtual por petición (lo activa <code>application.yaml</code>).'), ('spring-ai-starter-model-ollama', 'Trae <code>ChatModel</code> y, con él, <code>WebClient</code> para leer el stream.'), ('spring-boot-starter-webmvc-test', '<code>MockMvc</code>, JUnit y AssertJ. No hace falta Testcontainers: las pruebas usan un Ollama falso.')])])
    s += dos('a20f5', 'Con la librería o a mano', 'Comparación entre hablar con Ollama con un cliente HTTP propio y usar Spring AI.',
             ['Tú partes el NDJSON línea por línea', 'Tú conviertes nanosegundos a tiempos', 'Cambiar de motor es reescribir'],
             ['ChatModel.stream devuelve los trozos', 'Las duraciones llegan como Duration', 'Las opciones de Ollama van tipadas'],
             'Cliente HTTP propio', 'Spring AI', 5, 'Spring AI ahorra el parseo. Lo que no hace (listar y descargar modelos de memoria) son tres llamadas con <code>RestClient</code>.')

    s += '<h2 id="infraestructura">La infraestructura</h2>\n'
    s += ('<p>Primero el motor y la descarga; la API la construyes desde el paso 2 y la levantas en el paso 6. Las perillas de los experimentos son variables de entorno, así cambias una y vuelves a levantar.</p>\n')
    s += w('yaml', 'compose.yaml', 'Levanta Ollama, baja cuatro modelos una vez y arranca la API.', '<code>docker compose</code>.', 'Las variables de <code>.env</code>.', 'Tres servicios y un volumen.', 'ollama pull banco disco',
           ['Ollama con sus perillas, su volumen y su tope de memoria.', 'Una tarea que hace <code>pull</code> de cuatro modelos y termina.', 'La API, que espera a los dos.'],
           [('# Tres', [('name: a20', '<code>name</code> fija el nombre del proyecto: los contenedores no dependen de la carpeta.'), ('image: ollama', 'Versión fijada. La imagen pesa varios GB.'), ('OLLAMA_NUM_PARALLEL', 'Cuántas peticiones atiende a la vez cada modelo. El valor por defecto es 1 en CPU.'), ('OLLAMA_MAX_QUEUE', 'Cuántas peticiones esperan un modelo antes de contestar 503.'), ('OLLAMA_MAX_LOADED', 'Un solo modelo en memoria: pedir otro obliga a descargar el anterior.')]),
            ('    ports:', [('127.0.0.1:11434', 'Publicado solo en tu máquina.'), ('mem_limit', 'El tope que usarás para provocar la falta de memoria. Ollama lee el límite del cgroup.'), ('["CMD", "ollama", "list"]', 'Sano cuando su propia CLI le contesta.')]),
            ('  modelos:', [('entrypoint', 'La misma imagen, usada como cliente contra el servicio <code>ollama</code>.'), ('set -e', 'Si un <code>pull</code> falla, la tarea falla y la API no arranca.'), ('$$m', '<code>$$</code> le dice a Compose que no interpole: la variable es del shell.')]),
            ('  banco:', [('SPRING_AI_OLLAMA_BASE_URL', 'Dentro de la red de Compose, el motor se llama <code>ollama</code>.'), ('service_completed_successfully', 'La API arranca cuando los modelos ya están.'), ('"CMD", "bash"', 'La imagen no trae curl; bash puede abrir un socket con <code>/dev/tcp</code>.')])])
    s += entero('dockerfile', 'Dockerfile', 'Mete el jar compilado en una imagen con Java 25.', 'El servicio <code>banco</code>.', 'El jar de <code>target/</code>.', 'La imagen de la API.', 'banco')
    s += entero('bash', '.env.example', 'Las perillas, con sus valores de partida.', 'Compose, si lo copias como <code>.env</code>.', 'Nada.', 'Variables.', 'ollama banco')
    s += entero('bash', '.gitignore', 'Deja fuera lo compilado y tu <code>.env</code>.', 'Git.', 'Nada.', 'Un repositorio limpio.', 'banco')
    s += w('yaml', 'src/main/resources/application.yaml', 'Puerto, hilos virtuales, la conexión con Ollama y los tres límites propios.', 'Spring al arrancar.', 'Variables de entorno, que pisan estos valores.', 'La configuración.', 'banco ollama',
           ['Errores como ProblemDetail e hilos virtuales.', 'Dónde está Ollama y qué modelo usar si nadie dice otro.', 'Plazo, contexto y tope de tokens.'],
           [('server:', [('problemdetails', 'También los errores de validación salen en formato RFC 9457.'), ('virtual:', 'Cada petición HTTP corre en un hilo virtual: esperar al motor no ocupa un hilo del sistema.'), ('pull-model-strategy', 'La API no descarga modelos al arrancar.'), ('model: qwen', 'Spring AI exige un modelo por defecto; cada petición manda el suyo.')]),
            ('banco:', [('plazo:', 'El <dfn data-term="deadline">deadline</dfn> de una generación completa.'), ('num-ctx', 'El <dfn data-term="context-window">contexto</dfn> que se reserva. Fijarlo hace comparables las mediciones.'), ('max-tokens-tope', 'Nadie puede pedir una respuesta sin fin.')])])
    return s
