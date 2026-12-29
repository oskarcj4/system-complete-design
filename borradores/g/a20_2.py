from a20_com import *  # noqa: F401,F403
from seqdiag import seq

def parte2():
    s = '<h2 id="paso-a-paso">Paso a paso</h2>\n'
    s += ('<p>Ocho pasos. El primero mide una generación contra Ollama, sin Java; del segundo al sexto construyes el banco, que compila y se levanta en el sexto; los dos últimos son los experimentos. '
          'Antes de compilar, copia el wrapper de Maven (<code>mvnw</code>, <code>mvnw.cmd</code> y <code>.mvn/</code>) de A00 o genera uno con <code>mvn wrapper:wrapper</code>.</p>\n')

    # 1
    s += step('paso-motor', 'Paso 1. El motor, sin Java', step_map('ollama pull disco cliente', 'un prompt', 'líneas NDJSON', 'aparece el volumen con 4 modelos', '<a href="#ae-vida">la vida de un modelo</a>', '20 min, más la descarga'),
      '<p>Antes de envolverlo, habla con Ollama directamente para ver qué contesta. Levanta el motor y la tarea que descarga los modelos.</p>\n'
      + code('bash', 'cp .env.example .env\ndocker compose up -d ollama\ndocker compose run --rm modelos\ndocker compose exec ollama ollama list')
      + '<p>La lista tiene que mostrar las cuatro etiquetas. Ahora una generación cruda:</p>\n'
      + code('bash', "curl -sS http://localhost:11434/api/chat -d '{\n  \"model\": \"qwen2.5:0.5b-instruct-q4_K_M\",\n  \"messages\": [{\"role\": \"user\", \"content\": \"Di hola en cinco palabras.\"}],\n  \"options\": {\"num_predict\": 20}\n}'")
      + '<p>Llegan varias líneas, una por trozo, y la última trae <code>"done": true</code> con <code>load_duration</code>, <code>prompt_eval_count</code>, <code>prompt_eval_duration</code>, <code>eval_count</code> y <code>eval_duration</code>. Las duraciones vienen en nanosegundos <span class="badge badge--doc">Documentado</span> (<a href="https://docs.ollama.com/api/chat">API de chat de Ollama</a>). Todo el banco sale de esos campos y de tu propio reloj.</p>\n'
      + figure(seq('a20s1', 'El viaje de una generación', 'El cliente pide, banco abre el stream con Ollama, este carga el modelo si hace falta, procesa el prompt y devuelve trozos; la última línea trae las duraciones.',
                   [('c', 'Cliente'), ('b', 'banco'), ('o', 'ollama')],
                   [('c', 'b', 'POST /api/generar', 'req'), ('b', 'o', 'POST /api/chat (stream)', 'req'), ('note', 'o', 'carga, si no estaba'), ('note', 'o', 'prefill del prompt'),
                    ('o', 'b', 'primer trozo: aquí se mide el TTFT', 'res'), ('o', 'b', 'trozos (decode)', 'async'), ('o', 'b', 'done + duraciones', 'res'), ('b', 'c', 'medición JSON', 'res')]),
               '<b>Figura A20.6.</b> El viaje de un dato. Las notas son el tiempo que ves entre pedir y la primera palabra.')
      + why('Mirar el protocolo antes de poner una librería encima: sabes qué número sale de dónde.', 'Medir solo con un cronómetro desde fuera: daría el total y el TTFT, pero no cuánto fue carga, lectura o escritura.',
            'La descarga se corta por red o por disco lleno. Vuelve a correr <code>docker compose run --rm modelos</code>: <code>ollama pull</code> sigue desde lo que ya tiene.'))

    # 2
    s += step('paso-medicion', 'Paso 2. Qué entra y qué se mide', step_map('banco cliente', 'el JSON del pedido', 'los tipos de Java', 'la API todavía no existe', '<a href="#ae-fases">TTFT, prefill y decode</a>', '20 min'),
      '<p>Primero la clase principal y los límites; después los dos registros que definen el experimento: lo que pides y lo que sale.</p>\n'
      + entero('java', J + 'BancoApplication.java', 'Arranca Spring y registra las propiedades.', 'La JVM.', 'Argumentos.', 'La aplicación.', 'banco')
      + entero('java', J + 'BancoProps.java', 'Los tres límites como un record.', 'El generador.', '<code>application.yaml</code>.', 'Valores tipados.', 'banco')
      + w('java', J + 'generacion/Pedido.java', 'Valida un pedido de generación.', 'El controlador.', 'El JSON.', 'Un record ya validado.', 'banco cliente',
          ['Modelo y prompt obligatorios, con tamaño acotado.', 'keep_alive opcional.', 'Por defecto, evitar el caché de prefijo.'],
          [('package', []), ('/**', [('@NotBlank @Pattern', 'El nombre del modelo viaja hasta Ollama: se limita a los caracteres de una etiqueta.'), ('@Min(1)', 'Un tope de salida duro, además del de la configuración.'), ('-1|', 'Las formas de <code>keep_alive</code> que aceptamos: <code>-1</code> (no descargar), o un número con s, m o h.'), ('return sinCache == null', 'Sin decir nada, la medición evita el caché. Se explica en el paso 7.')])])
      + entero('java', J + 'generacion/Medicion.java', 'El resultado de una generación.', 'La respuesta de la API y el banco.', 'Lo que arma el generador.', 'JSON.', 'banco')
      + dos('a20f22', 'Pedido y Medicion', 'El Pedido lleva cinco campos de entrada; la Medicion, diez de salida.',
            ['modelo y prompt', 'maxTokens, de 1 a 512', 'keepAlive y sinCache'], ['ttftMs, totalMs, cargaMs', 'tokensPrompt, prefillMs', 'tokensSalida, decodeMs', 'tokensPorSegundo, motivoFin, texto'],
            'Pedido: lo que entra', 'Medicion: lo que sale', 22, 'Las dos estructuras del experimento. <code>modelo</code> vuelve en la medición para que cada fila se explique sola.')
      + dos('a20f7', 'Dos relojes', 'El reloj de la API mide TTFT y total; el de Ollama, carga, prefill y decode.',
            ['ttftMs: hasta el primer trozo', 'totalMs: hasta que termina', 'Incluye red y esperas'], ['cargaMs: load_duration', 'prefillMs: prompt_eval_duration', 'decodeMs: eval_duration'],
            'Reloj de la API', 'Reloj de Ollama', 7, 'Si el TTFT es mucho mayor que carga más prefill, la diferencia es espera: tu petición hizo fila.')
      + why('Guardar los dos relojes. La diferencia entre ellos es la fila, que ninguno de los dos ve solo.', 'Un único "tiempo de respuesta": no permite saber qué optimizar.',
            '<code>ttftMs</code> en 0: el modelo no devolvió texto (por ejemplo, <code>maxTokens</code> demasiado chico). No es un TTFT de cero.'))

    # 3
    s += step('paso-generador', 'Paso 3. Generar en streaming, medir y clasificar el fallo', step_map('banco ollama', 'un Pedido', 'una Medicion o un FalloGeneracion', 'ya se habla con el motor desde Java', '<a href="#ae-fases">streaming</a>', '45 min'),
      '<p>El corazón. Se pide en streaming aunque la respuesta de tu API no sea un stream: es la única forma de ver cuándo llega el primer token.</p>\n'
      + w('java', J + 'generacion/FalloGeneracion.java', 'Los tipos de fallo y su estado HTTP.', 'El generador los crea; la capa web los traduce.', 'Tipo, detalle y causa.', 'Una excepción.', 'banco',
          ['Seis tipos, cada uno con su estado.'],
          [('package', [('COLA_LLENA(503)', 'Seis fallos distintos porque quien llama hace algo distinto con cada uno: reintentar, cambiar de modelo o avisar.')]), ('    private final Tipo tipo;', [])])
      + w('java', J + 'generacion/Clasificador.java', 'Traduce las excepciones del cliente a un FalloGeneracion.', 'El generador.', 'Una excepción de Reactor o de WebClient.', 'Un fallo clasificado.', 'banco ollama',
          ['Desenvolver la excepción de Reactor.', 'Separar plazo, conexión y respuesta de error.', 'Según el estado y el texto, elegir el tipo.'],
          [('package', []), ('/** Traduce', [('Exceptions.unwrap', 'Reactor envuelve las excepciones chequeadas; hay que abrir el envoltorio.'), ('TimeoutException', 'Venció el plazo.'), ('WebClientRequestException', 'La petición no llegó a salir: Ollama apagado o nombre mal puesto.')]),
           ('    private static FalloGeneracion segunRespuesta', [('estado == 503', 'Cola llena.'), ('texto.contains("memory")', 'Sin memoria llega como 500, con un mensaje que habla de memoria o de que el proceso del motor terminó. Es una heurística: el cuerpo completo queda en el log.')])])
      + figure(flow('a20f8', 'Del error al estado', 'WebClientRequestException es motor caído; TimeoutException es plazo; una respuesta 503, 404 o 500 se distingue por estado y texto.',
                    [('Sin conexión', 'MOTOR_CAIDO 503'), ('Plazo vencido', 'PLAZO 504'), ('HTTP 503', 'COLA_LLENA 503'), ('HTTP 500', 'memoria: 503, otro: 502')], 'service'),
               '<b>Figura A20.8.</b> Cuatro orígenes de fallo. El quinto, 404, es un modelo que no descargaste.')
      + w('java', J + 'generacion/Generador.java', 'Arma el prompt, abre el stream, cronometra y arma la Medicion.', 'El controlador y el banco.', 'Un Pedido.', 'Una Medicion o una excepción.', 'banco ollama',
          ['Preparar el prompt con sus opciones.', 'Anotar la hora de inicio.', 'Por cada trozo: si trae texto, marcar el primer token y acumular.', 'Esperar el final con un plazo global.', 'Del último mensaje, sacar las duraciones de Ollama.'],
          [('package', []), ('/** Pide una generación', [('private final ChatModel modelo', 'La interfaz de Spring AI. El starter de Ollama crea la implementación.')]),
           ('    public Medicion generar', [('AtomicLong primerToken', 'Los trozos llegan en un hilo de Reactor, distinto del que espera: por eso <code>AtomicLong</code>, <code>AtomicReference</code> y <code>StringBuffer</code>.'), ('compareAndSet(0', 'Solo el primer trozo con texto escribe la marca.'), ('.timeout(props.plazo())', 'Va después de <code>then()</code>: cuenta desde que te suscribes hasta que todo termina, no entre trozo y trozo.'), ('.block()', 'El hilo virtual de la petición espera aquí sin ocupar un hilo del sistema.')]),
           ('    private Prompt prompt', [('UUID.randomUUID()', 'El identificador va primero, en el mensaje de sistema, para que nada del prompt coincida con la petición anterior.'), ('.numPredict', 'Tope de tokens de salida, recortado al de la configuración.'), ('.temperature(0.0)', 'Temperatura 0 y semilla fija: menos variación entre repeticiones (<a href="../modules/m121-prefill-decode-a-fondo.html#muestreo">M12.1. Muestreo</a>).')], ''),
           ('        if (pedido.keepAlive()', [('return new Prompt', 'Las opciones de una petición <b>reemplazan</b> a las de la configuración, no se suman: por eso aquí van todas.')]),
           ('    private static Medicion medir', [('get("done")', 'Sin el mensaje final no hay medición: un stream cortado es un fallo, no una respuesta corta.'), ('int tokensSalida', 'Spring AI publica los campos de Ollama como metadatos de la respuesta.'), ('double porSegundo', 'Tokens de salida entre el tiempo de decode. No incluye carga ni prefill.')]),
           ('        return new Medicion(', [('primerToken == 0', 'De nanosegundos a milisegundos.'), ('getFinishReason', '<code>stop</code> si terminó solo, <code>length</code> si chocó con el tope.')])])
      + why('Un plazo sobre la generación completa, y cancelar al vencer.', 'Un timeout de lectura entre trozos: un modelo que escribe lento pero sin parar no lo dispara nunca.',
            'Un stream que se corta a mitad devuelve texto parcial y ningún <code>done</code>. Sin la comprobación, lo anotarías como una respuesta rápida.')
      + dos('a20f9', 'Plazo entre trozos o plazo total', 'Con plazo entre trozos una respuesta lenta nunca vence; con plazo total vence a los 120 segundos.',
            ['Cada trozo reinicia el reloj', 'Un token cada 2 s: nunca vence', 'La petición puede durar horas'], ['Un solo reloj desde el inicio', 'Vence a los 120 s', 'Se cancela y Ollama deja de generar'],
            'Entre trozos', 'Total', 9, 'El plazo total protege la CPU: cancelar cierra la conexión con Ollama.'))

    # 4
    s += step('paso-api', 'Paso 4. La API y sus errores', step_map('banco cliente', 'HTTP', 'JSON o ProblemDetail', 'hay algo que llamar', '<a href="#endpoints">los endpoints</a>', '20 min'),
      '<p>El controlador no decide nada: valida y delega. Ya nombra al banco del paso 6, así que compila a partir de ese paso.</p>\n'
      + w('java', J + 'web/GeneracionController.java', 'Los endpoints de generar, banco y salud.', 'curl, Gatling y el healthcheck.', 'JSON.', 'La medición o el resumen.', 'banco cliente',
          ['Recibir, validar, delegar.'],
          [('package', []), ('@RestController', [('@PostMapping("/generar")', '<code>@Valid</code> rechaza con 400 antes de tocar el motor.'), ('@GetMapping("/salud")', 'No llama a Ollama: la salud de la API no depende de que el modelo esté libre.')])])
      + w('java', J + 'web/Errores.java', 'Convierte fallos en ProblemDetail.', 'Spring, ante una excepción.', 'Un FalloGeneracion.', 'Estado, cuerpo y, a veces, Retry-After.', 'banco cliente',
          ['Registrar el detalle completo.', 'Responder una frase y el tipo.', 'Con cola llena, decir cuándo reintentar.'],
          [('package', []), ('/** Los fallos', [('cuerpo.setProperty("tipo"', 'Un campo estable para que los scripts no dependan de la frase.'), ('HttpHeaders.RETRY_AFTER', 'Solo la cola llena es pasajera. Reintentar una falta de memoria da lo mismo otra vez.')]),
           ('    @ExceptionHandler(RestClientException', [('El cuerpo crudo', 'El texto de Ollama puede traer rutas y detalles internos: va al log, no al cliente.')])])
      + why('Errores con un <code>tipo</code> estable y detalle solo en el log.', 'Reenviar el error de Ollama tal cual: ata a tus clientes al motor y filtra detalles.',
            'Un <code>catch</code> que devuelva 200 con texto vacío: el banco contaría como éxito una generación que no existió.')
      + figure(flow('a20f10', 'Qué hace el cliente con cada error', 'Cola llena: reintentar más tarde; memoria: cambiar de modelo; plazo: pedir menos tokens; motor caído: avisar.',
                    [('COLA_LLENA', 'reintenta en 5 s'), ('SIN_MEMORIA', 'modelo más chico'), ('PLAZO', 'menos tokens'), ('MOTOR_CAIDO', 'revisar el motor')], 'edge'),
               '<b>Figura A20.10.</b> Un tipo por cada acción distinta de quien llama.'))

    # 5
    s += step('paso-modelos', 'Paso 5. Mirar y vaciar la memoria del motor', step_map('banco ollama disco', 'un nombre de modelo', 'qué hay en disco y en memoria', 'puedes provocar un arranque en frío', '<a href="#ae-vida">keep_alive</a>', '15 min'),
      w('java', J + 'modelos/OllamaAdmin.java', 'Tres llamadas que no son generar.', 'El controlador de modelos.', 'La URL de Ollama.', 'Listas de modelos.', 'banco ollama disco',
        ['Listar disco: GET /api/tags.', 'Listar memoria: GET /api/ps.', 'Descargar: POST /api/generate con keep_alive 0.'],
        [('package', []), ('/** Lo que no es generar', [('RestClient.Builder', 'El builder que configura Spring Boot.'), ('record EnMemoria', '<code>/api/ps</code> informa el tamaño cargado, cuándo vence y con qué contexto.')]),
         ('    private record Etiquetas', [('"keep_alive", 0', 'Una petición sin prompt con <code>keep_alive</code> en 0 saca el modelo de memoria <span class="badge badge--doc">Documentado</span> (<a href="https://docs.ollama.com/faq">FAQ</a>).')])])
      + w('java', J + 'web/ModelosController.java', 'Expone el estado y la descarga de memoria.', 'Los scripts.', 'El nombre del modelo en el cuerpo.', '200 o 204.', 'banco cliente',
        ['El modelo va en el cuerpo, no en la ruta.'],
        [('package', []), ('@RestController', [('record Modelo(', 'Las etiquetas llevan <code>:</code> y a veces <code>/</code>: en el cuerpo no hay que escaparlas.'), ('HttpStatus.NO_CONTENT', 'No hay nada que devolver.')])])
      + why('Poder descargar un modelo desde el banco.', 'Reiniciar el contenedor para medir en frío: mide también el arranque del servidor y tarda mucho más.',
            'Descargar mientras otra petición usa el modelo: se libera cuando esa termina, y tu medición "en frío" no lo es. Mide con la API sin carga.')
      + figure(flow('a20f11', 'Medir en frío', 'Descargar, comprobar con /api/ps, generar en frío y generar de nuevo en caliente.',
                    [('Descargar', 'keep_alive 0'), ('Comprobar', '/api/ps vacío'), ('Generar', 'en frío'), ('Generar', 'en caliente')], 'gpu'),
               '<b>Figura A20.11.</b> La diferencia en <code>cargaMs</code> entre las dos últimas es tu arranque en frío.'))

    # 6
    s += step('paso-banco', 'Paso 6. El banco: repetir y resumir', step_map('banco cliente', 'una Corrida', 'percentiles y throughput', 'ya puedes comparar', '<dfn data-term="percentil">percentiles</dfn>', '20 min'),
      '<p>Una medición suelta no dice nada: el sistema operativo, la temperatura del procesador y lo que tengas abierto mueven el número. La versión tradicional repite en serie; <a href="#hilos">la versión con hilos</a> llega después.</p>\n'
      + entero('java', J + 'banco/Corrida.java', 'El pedido de una corrida.', 'El controlador.', 'JSON.', 'Un record.', 'banco cliente')
      + dos('a20f23', 'Corrida y Resumen', 'La Corrida pide N repeticiones de un prompt; el Resumen cuenta las terminadas y los fallos y da percentiles.',
            ['modelo y prompt', 'maxTokens', 'repeticiones, de 1 a 50', 'sinCache'], ['pedidas, terminadas, fallos', 'duracionMs', 'ttftP50Ms, ttftP95Ms, totalP95Ms', 'tokensPorSegundoP50 y Total'],
            'Corrida: lo que entra', 'Resumen: lo que sale', 23, 'Muchas mediciones entran a un solo resumen. Los fallos se cuentan por tipo.')
      + entero('java', J + 'banco/Estadistica.java', 'Percentil por rango más cercano.', 'El resumen.', 'Una lista de números.', 'Un número de la lista.', 'banco')
      + figure(svg('a20f12', 770, 130, 'Percentil por rango más cercano', 'Veinte valores ordenados; el p50 es el de la posición 10 y el p95 el de la posición 19.',
                   ''.join(f'<rect class="{"dg-ok" if i in (10, 19) else "dg-box"}" x="{20 + (i - 1) * 37}" y="30" width="33" height="40" rx="6"/>' + text(36 + (i - 1) * 37, 55, str(i), 'dg-small', 'middle') for i in range(1, 21))
                   + text(369, 100, 'p50: posición techo(0.50 × 20) = 10', 'dg-tiny', 'middle') + text(742, 100, 'p95: posición 19', 'dg-tiny', 'end')),
               '<b>Figura A20.12.</b> Con 20 repeticiones, el p95 es el penúltimo. Con menos de 20, es el máximo.')
      + w('java', J + 'banco/Resumen.java', 'Junta las mediciones en un resumen.', 'La respuesta de /api/banco.', 'Las que salieron bien y el conteo de fallos.', 'Percentiles y throughput.', 'banco',
          ['Sumar tokens y dividir por la duración de la corrida.', 'Percentiles de lo que salió bien.'],
          [('package', []), ('    public static Resumen de', [('double total', 'El <b>throughput</b>: todos los tokens entre el tiempo de reloj de la corrida entera.'), ('return new Resumen', 'Los percentiles son solo de las generaciones que terminaron; los fallos van aparte.')])])
      + w('java', J + 'banco/BancoService.java', 'Corre las repeticiones en serie.', 'El controlador.', 'Una Corrida.', 'Un Resumen.', 'banco ollama',
          ['Repetir N veces.', 'Si una falla, contarla y seguir.', 'Medir la corrida entera.'],
          [('package', []), ('@Service', [('for (int i = 0', 'Una después de otra: la concurrencia es 1 y el throughput es casi la velocidad de una petición.'), ('fallos.merge', 'Un fallo también es un dato de la corrida.')])])
      + why('Contar los fallos al lado de los percentiles.', 'Promediar tiempos: una carga en frío entre 19 respuestas rápidas desplaza la media y esconde el caso normal.',
            'Percentiles de las pocas que salieron bien: si 18 de 20 fallan, el p50 puede verse excelente. Lee siempre <code>terminadas</code> primero.')
      + '<p>Para llamarlo desde la terminal, dos scripts: las funciones comunes y una generación resumida en una línea.</p>\n'
      + w('bash', 'scripts/lib.sh', 'Funciones que usan los demás scripts.', 'Los otros cinco scripts.', 'BASE y MODELO.', 'Peticiones y una línea por medición.', 'cliente',
          ['Armar el JSON con jq.', 'Resumir una medición en una línea.', 'Fabricar un prompt largo.'],
          [('# Lo comparten', [('set -euo', 'El script se detiene ante el primer error.'), ('jq -n', 'jq arma el JSON y escapa comillas y saltos de línea del prompt.')]),
           ('# fila:', [('if .tipo', 'Si la respuesta es un error, muestra su tipo.'), ('for _ in $(seq', 'El mismo párrafo repetido: el largo crece de forma controlada.')])])
      + entero('bash', 'scripts/medir.sh', 'Una generación, completa y resumida.', 'Tú.', 'Un prompt opcional.', 'JSON y una línea.', 'cliente banco')
      + try_('./mvnw -q -DskipTests package\ndocker compose up -d --build --wait\nbash scripts/medir.sh', 'Primero el JSON de la medición y después una línea con <code>ttft</code>, <code>prefill</code>, <code>decode</code> y <code>tok/s</code>.'))

    # 7
    s += step('paso-prefill', 'Paso 7. Prefill contra decode, sin trampa', step_map('cliente banco ollama', 'prompts de largo creciente', 'dos curvas distintas', 'los scripts de medición', '<dfn data-term="prefix-caching">caché de prefijo</dfn>', '30 min'),
      '<p>Si mandas dos veces el mismo prompt, el motor puede reusar el trabajo de los tokens que coinciden desde el principio y el prefill de la segunda casi desaparece. Es una buena optimización (<a href="../modules/m15-motores-inferencia.html#prefix">M15. Prefix caching</a>) y arruina la medición. Por eso el generador pone un identificador único al principio.</p>\n'
      + dos('a20f13', 'Con y sin identificador único', 'Sin identificador, la segunda petición reusa el prefijo y su prefill es corto; con identificador al principio, lee todo otra vez.',
            ['Mismo comienzo que antes', 'El motor reusa lo que coincide', 'prefill casi nulo en la 2.ª pasada'], ['"Sesión a3f…" es lo primero', 'Nada coincide desde el inicio', 'prefill completo en cada pasada'],
            'sinCache=false', 'sinCache=true', 13, 'El identificador va al principio. Al final no serviría: todo lo anterior seguiría coincidiendo.')
      + entero('bash', 'scripts/prefill.sh', 'Cuatro largos de prompt y la prueba del caché.', 'Tú.', 'MODELO.', 'Seis líneas.', 'cliente banco ollama')
      + try_('bash scripts/prefill.sh', 'En las cuatro primeras líneas, <code>prefill</code> crece con <code>prompt</code> y <code>tok/s</code> se mantiene parecido. En las dos últimas, la segunda pasada tiene un <code>prefill</code> mucho menor. Comprueba que la columna <code>prompt</code> crece en cada línea: si se estanca, pasaste los 4&#8239;096 tokens del contexto.')
      + why('Medir sin caché por defecto, y medir el caché como un experimento aparte.', 'Desactivar el caché en el motor: medirías un sistema distinto del que vas a usar.',
            'Un prompt más largo que el contexto se recorta sin error y el prefill deja de crecer: lo ves porque <code>prompt</code> se estanca.'))

    # 8
    s += step('paso-cuantizacion', 'Paso 8. Cuantización y paralelismo', step_map('cliente banco ollama disco', 'dos cuantizaciones y tres valores de paralelismo', 'tus tablas', 'Gatling entra en juego', '<a href="#ae-memoria">memoria</a> y <dfn data-term="continuous-batching">batching</dfn>', '1 h'),
      '<p>Antes de medir, calcula. Los tamaños de archivo salen del registro de Ollama; las capas, las cabezas y el tamaño de cabeza, del <code>config.json</code> de cada modelo en Hugging Face <span class="badge badge--doc">Documentado</span> (<a href="https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct/blob/main/config.json">0.5B</a>, <a href="https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct/blob/main/config.json">1.5B</a>).</p>\n'
      + table(['Modelo', 'Parámetros', 'Archivo q4_K_M', 'Archivo q8_0'], [
            ['Qwen2.5 0.5B', '494 032 768', '397 807 936 B', '531 068 224 B'],
            ['Qwen2.5 1.5B', '1 543 714 304', '986 048 512 B', '1 646 573 056 B']], right=(1, 2, 3))
      + '<p>El KV cache guarda, por token, una clave y un valor por capa: <code>2 × capas × cabezas_kv × tamaño_cabeza × 2 bytes</code> (en 16 bits).</p>\n'
      + table(['Modelo', 'Cuenta por token', 'Con 4 096 tokens', 'Con paralelismo 4'], [
            ['0.5B', '2 × 24 × 2 × 64 × 2 = 12 288 B', '50 MB', '201 MB'],
            ['1.5B', '2 × 28 × 2 × 128 × 2 = 28 672 B', '117 MB', '470 MB']], right=(2, 3))
      + figure(svg('a20f14', 770, 220, 'Memoria calculada', 'Barras de pesos más KV cache para los cuatro modelos con un hueco: 0.45, 0.58, 1.10 y 1.76 GB.',
                   ''.join(text(20, 37 + i * 46, n, 'dg-small') + f'<rect class="dg-layer" style="--c: var(--l-gpu)" x="150" y="{20 + i * 46}" width="{p * 0.3:g}" height="26" rx="4"/>'
                           + f'<rect class="dg-layer" style="--c: var(--l-cache)" x="{150 + p * 0.3:g}" y="{20 + i * 46}" width="{k * 0.3:g}" height="26" rx="4"/>'
                           + text(f'{156 + (p + k) * 0.3:g}', 37 + i * 46, f'{p} + {k} MB', 'dg-tiny')
                           for i, (n, p, k) in enumerate([('0.5B q4_K_M', 398, 50), ('0.5B q8_0', 531, 50), ('1.5B q4_K_M', 986, 117), ('1.5B q8_0', 1647, 117)]))
                   + text(20, 210, 'Pesos + KV cache de un hueco de 4 096 tokens. Faltan los búferes de cómputo y el proceso.', 'dg-tiny')),
               '<b>Figura A20.14.</b> Es un piso, no el total. Compáralo con la columna SIZE de <code>ollama ps</code>.')
      + '<p>Con <code>OLLAMA_NUM_PARALLEL</code>, el contexto reservado se multiplica: la memoria crece con <code>paralelismo × contexto</code> <span class="badge badge--doc">Documentado</span> (<a href="https://docs.ollama.com/faq">FAQ de Ollama</a>).</p>\n'
      + entero('bash', 'scripts/cuantizacion.sh', 'El mismo prompt en las dos cuantizaciones, tres veces.', 'Tú.', 'TAMANO.', 'Seis líneas y los tamaños.', 'cliente banco ollama disco')
      + entero('bash', 'scripts/frio.sh', 'Descarga el modelo y mide dos generaciones.', 'Tú.', 'MODELO.', 'Dos líneas y lo que quedó en memoria.', 'cliente banco ollama')
      + '<p>Para la concurrencia, la carga viene de fuera. El proyecto de Gatling es independiente.</p>\n'
      + w('xml', 'load/pom.xml', 'Gatling y su plugin.', 'Maven.', 'Nada.', 'La tarea gatling:test.', 'cliente',
          ['Java 25, Gatling y qué simulación correr.'],
          [('<?xml', []), ('  <dependencies>', [('gatling-charts-highcharts', 'Gatling con sus reportes HTML.'), ('<simulationClass>', 'La única simulación del proyecto.')])])
      + w('java', 'load/src/test/java/banco/GenerarSimulation.java', 'N usuarios a la vez contra /api/generar.', 'paralelo.sh y tú.', 'usuarios, rondas y modelo.', 'Un reporte con percentiles.', 'cliente banco',
          ['Todos los usuarios entran a la vez.', 'Cada uno pide varias generaciones seguidas, cada una con un tema distinto.', 'La prueba falla si hubo algún error.'],
          [('package', []), ('/** N usuarios', [('Integer.getInteger("usuarios"', 'Se cambian desde la línea de comandos con <code>-D</code>.'), ('UUID.randomUUID', 'Un tema distinto por petición, además del identificador que pone la API.')]),
           ('    private final ScenarioBuilder', [('requestTimeout', 'Más que el plazo de la API (120 s), para que el que corte sea ella.'), ('atOnceUsers', 'Todos a la vez: es la concurrencia que quieres estudiar.'), ('failedRequests', 'Cualquier no-200 hace fallar la corrida.')])])
      + entero('bash', 'scripts/paralelo.sh', 'La misma carga con paralelismo 1, 2 y 4.', 'Tú.', 'Nada.', 'Tres reportes de Gatling y tres ollama ps.', 'cliente banco ollama')
      + figure(tiempo_paralelo(), '<b>Figura A20.15.</b> Con paralelismo 1, los demás esperan: TTFT alto y desparejo. Con 4, empiezan antes pero cada uno escribe más lento, porque comparten los mismos núcleos.')
      + why('Probar el paralelismo con la misma carga y cambiar una sola variable.', 'Subir el paralelismo y la carga a la vez: no sabrías cuál movió el número.',
            'Más paralelismo no es más capacidad en una CPU: el throughput total puede subir un poco o nada, y el TTFT y los tokens por segundo de cada uno son lo que cambia. Míralo en tu tabla.'))
    return s

def tiempo_paralelo():
    b, h = tiempo('a20f', [('NUM_PARALLEL=1', [(0, 24, 'A', 'gpu'), (24, 48, 'B', 'gpu'), (48, 72, 'C', 'gpu'), (72, 96, 'D', 'gpu')]),
                           ('NUM_PARALLEL=4', [(0, 92, 'A, B, C y D a la vez, cada uno más lento', 'service')])])
    return svg('a20f15', 770, h, 'Cuatro peticiones en serie o a la vez', 'Con un hueco las cuatro van en fila; con cuatro huecos avanzan juntas y cada una tarda casi lo que la fila entera.', b)
