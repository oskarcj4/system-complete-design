# Paso a paso.
J = 'api/src/main/java/lab/cuotas/'
L = 'api/src/main/resources/lua/'


def paso(sid, title):
    add(f'<h3 id="{sid}">{title}</h3>\n')


add('<h2 id="paso-a-paso">Paso a paso</h2>\n')
add('<p>Ocho pasos: primero la cuenta, después lo que se guarda, la admisión, el turno, el cierre, la puerta HTTP, el gateway y el arranque.</p>\n')

# 1
paso('paso-router', '1. El router y la cuenta de la reserva')
add('<p>Antes de generar no sabes cuánto va a costar (<a href="' + M18 + '#estimar">M18</a>). Se reserva el peor caso: los tokens de entrada estimados (unos 4 caracteres por token, más 20 de la plantilla del chat) más <code>maxTokens</code> de salida, por el peso del modelo. Hasta 80 tokens estimados atiende el chico, con peso 1; más largo, el mediano, con peso 3.</p>\n')
add(table(['Prompt', 'Caracteres', 'Entrada estimada', 'Modelo', 'Reserva'], [
    ['<code>Di hola en una frase</code>', '20', '5 + 20 = 25', 'qwen3:0.6b', '(25 + 256) × 1 = 281'],
    ['400 letras', '400', '100 + 20 = 120', 'qwen3:1.7b', '(120 + 256) × 3 = 1128'],
    ['El máximo, 4000', '4000', '1000 + 20 = 1020', 'qwen3:1.7b', '(1020 + 256) × 3 = 3828'],
], right=(1, 4)))
add('<p>El balde tiene 4000 unidades y se recarga a 10 por segundo: uno vacío tarda 400&#8239;s en llenarse. Como la petición más cara son 3828, con estos valores el 413 no sale nunca; aparece si bajas <code>lab.capacity</code>.</p>\n')
fg(3, flow('fa223', 'Cómo se elige el modelo y la reserva', 'El prompt se estima en tokens; según el umbral de 80 va al chico o al mediano; la reserva es entrada más salida máxima por el peso.',
           [('Prompt', 'N caracteres'), ('Estimar', 'N/4 + 20'), ('¿80 o menos?', 'chico x1, mediano x3'), ('Reservar', '(entrada + salida) x peso')], 'gpu'),
   'El router decide con una cuenta, sin llamar a ningún modelo.')
add(why('Elegir por largo estimado y cobrar por peso: es barato, predecible y se explica en una frase.',
        'Un clasificador que lea el prompt y decida si es difícil. Cuesta otra generación en la misma CPU. Tampoco se reserva lo justo: si la salida se alarga, no habría con qué pagarla.',
        'Un prompt corto y difícil va al modelo chico y contesta mal. Y la estimación de 4 caracteres por token falla con dígitos, emojis u otros alfabetos (lo provocas en <a href="#falla-larga">la falla 4</a>).'))
walk('java', J + 'Router.java', rd(J + 'Router.java'), 'Estima la entrada, elige modelo y calcula la reserva.', 'ApiController.', 'El prompt y maxTokens.', 'Modelo, peso y costo.', 'api',
     ['Estimar los tokens de entrada.', 'Si no pasa el umbral, modelo chico; si no, mediano.', 'Costo: entrada estimada más salida máxima, por el peso.'],
     [('package', [('estimateInputTokens', 'La división se redondea hacia arriba: <code>(n + 3) / 4</code>.'), ('boolean small', 'El umbral incluye el borde: con 80 tokens exactos va al chico.')])])

# 2
paso('paso-redis', '2. Lo que vive en Redis')
add('<p>No hay base de datos relacional: todo vive en unas pocas claves de Redis. El saldo se guarda como <b>cuánto había y cuándo</b>; la recarga se calcula al leer, así no hace falta un proceso que rellene (es el <a href="' + M18 + '#reservar-codigo">balde de M18</a>). El reloj es el de Redis, <code>TIME</code>, para que dos procesos con relojes distintos no recarguen distinto (<a href="' + M18 + '#reloj-balde">18.8</a>).</p>\n')
b = []
for i, (k, t, v) in enumerate([
        ('quota:{user}', 'hash', 'tokens, ts'), ('job:{id}', 'hash, 1 h', 'user, state, cost, answer'),
        ('queue', 'sorted set', 'id, por número de llegada'), ('reservations', 'sorted set', 'id, por plazo en ms'),
        ('lock:gen', 'string con TTL', 'id|owner'), ('active:{user} y hb:{id}', 'string con TTL', 'una por persona; latido')]):
    x, y = 20 + (i % 2) * 373, 16 + (i // 2) * 84
    b.append(f'<rect class="dg-layer" style="--c: var(--l-cache)" x="{x}" y="{y}" width="357" height="70" rx="8"/>')
    b.append(text(x + 12, y + 24, k, 'dg-label dg-mono'))
    b.append(text(x + 12, y + 44, t, 'dg-tiny'))
    b.append(text(x + 12, y + 60, v, 'dg-tiny dg-mono'))
fg(4, svg('fa224', 770, 268, 'Las claves de Redis', 'quota por persona, job por trabajo, queue y reservations como sorted sets, lock:gen con TTL, y active y hb.', ''.join(b)),
   'Las estructuras de datos del sistema. Un script Lua las cambia juntas.')
add(why('Todo en Redis y cada cambio en un script Lua, que Redis ejecuta sin intercalar otro comando.',
        'Leer el saldo, decidir en Java y escribir: es la carrera de <a href="#hilos-carrera">la versión con hilos</a>. <code>MULTI</code> agrupa escrituras pero no deja decidir con lo leído; <code>WATCH</code> sirve, a cambio de reintentar.',
        'Un script lento detiene a todo Redis. Y estos scripts arman claves dentro (<code>job:</code>, <code>active:</code>): en Redis Cluster habría que declararlas y agruparlas con hash tags (<a href="' + M18 + '#redis-cluster">18.8</a>).'))

# 3
paso('paso-admitir', '3. Admitir: cobrar y encolar en un solo paso')
add('<p><code>admit.lua</code> hace cuatro preguntas (¿cabe en el balde?, ¿ya tiene una petición?, ¿hay lugar en la cola?, ¿le alcanza?) y solo si todas pasan escribe. Si le falta saldo, el <code>Retry-After</code> sale de la cuenta <code>techo((costo − saldo) / recarga)</code>. Con 100 unidades y un costo de 281: <code>techo(181 / 10) = 19</code> segundos. Para <code>busy</code> (5&#8239;s) y <code>queue_full</code> (15&#8239;s) no hay cuenta posible, porque no sabes cuánto va a tardar el de adelante: son valores fijos.</p>\n')
fg(5, flow('fa225', 'Las preguntas de admit, en orden', 'Cabe en el balde, no hay otra petición, hay lugar en la cola, alcanza el saldo; después cobra y encola.',
           [('¿Cabe?', 'si no, 413'), ('¿Libre?', 'si no, 429 busy'), ('¿Hay lugar?', 'si no, 429 queue_full'), ('¿Alcanza?', 'si no, 429 no_quota'), ('Cobrar', 'quota'), ('Encolar', 'queue, hb'), ('Plazo', 'reservations'), ('202', 'id y posición')], 'cache'),
   'Ningún rechazo deja rastro: se escribe solo cuando las cuatro respuestas son sí.')
add(why('Cobrar al admitir, no al empezar a generar. Así, quien está en la cola ya tiene su saldo apartado.',
        'Cobrar al final, con lo real: mientras la cola avanza, una persona podría encolar mucho más de lo que puede pagar.',
        'Si el proceso muere entre reservar y reconciliar, el saldo queda apartado. Por eso cada reserva tiene un plazo y un barrido (<a href="#paso-cerrar">paso 5</a>).'))
walk('sql', L + 'admit.lua', rd(L + 'admit.lua'), 'Admite o rechaza un trabajo, todo o nada.', 'QuotaStore.admit.', 'Cinco claves y doce argumentos.', 'OK con saldo y posición, o el motivo y los segundos.', 'redis',
     ['Tomar la hora de Redis.', 'Rechazar sin escribir si no cabe, está ocupado o la cola está llena.', 'Calcular el saldo con la recarga.', 'Cobrar, guardar el trabajo y ponerlo en la cola con su plazo.'],
     [('-- Admite', [("redis.call('TIME')", 'La hora de Redis en milisegundos: <code>TIME</code> da segundos y microsegundos.'), ('if cost > capacity', 'Los tres rechazos baratos van antes de tocar el saldo.')]),
      ('local b = ', [('math.min(capacity', 'Recarga perezosa: lo guardado más el tiempo transcurrido, con tope.'), ('if tokens < cost', 'La cuenta del <code>Retry-After</code>.'), ('EXPIRE', 'Una clave que venció equivale a un balde lleno, así que borrarla no regala ni quita nada.')]),
      ('local job', [("'hb:'", 'El latido: si nadie pregunta por el trabajo, esta clave vence.'), ("'INCR'", 'El número de llegada es el score de la cola: orden estricto, sin empates. <code>ZRANK + 1</code> es tu posición, sin contar al que está generando.')])])
entero('java', J + 'QuotaStore.java', rd(J + 'QuotaStore.java'), 'Envuelve los siete scripts y traduce sus respuestas a tipos de Java.', 'La api, el worker, el barrido y las métricas.', 'Usuario, prompt, id.', 'Admission, Job, Swept, JobView.', 'api worker redis')
entero('sql', L + 'balance.lua', rd(L + 'balance.lua'), 'Calcula el saldo con la recarga sin escribir.', 'GET /v1/me.', 'La clave del saldo.', 'Un entero.', 'redis')

# 4
paso('paso-turno', '4. El turno: una generación a la vez')
add('<p><code>take.lua</code> entrega el primero de la cola solo si nadie tiene <code>lock:gen</code>. El lock es un <b>lease</b>: vence solo a los 30&#8239;s, y el worker lo renueva cada 10 mientras genera. Si el worker muere, nadie tiene que soltarlo (<a href="../modules/m06-teoria-distribuida.html">M06</a>).</p>\n')
add('<p>Hay un caso que se olvida: el script corre en Redis, pero la respuesta no llega (un timeout de 2&#8239;s). El trabajo quedó en <code>running</code> y el worker cree que no tomó nada. Como su siguiente <code>take</code> llega con el mismo <code>owner</code>, el script le devuelve ese mismo trabajo en lugar de dejarlo morir. Por eso un <code>owner</code> es un solo hilo, y <code>runOnce</code> es <code>synchronized</code>.</p>\n')
fg(6, seqdiag.seq('fa226', 'La respuesta de take se pierde', 'El worker pide turno, Redis marca el trabajo como running pero la respuesta no llega; en el siguiente take, con el mismo owner, recibe el mismo trabajo.',
                  [('w', 'worker w1'), ('r', 'Redis')],
                  [('w', 'r', 'take(w1)', 'req'), ('note', 'r', 'lock:gen = 6f1c|w1'), ('cut', 'la respuesta se pierde'), ('w', 'r', 'take(w1)', 'req'), ('r', 'w', 'el mismo trabajo', 'res')]),
   'Sin esta rama, el trabajo se cerraría como fallido a los 30&#8239;s sin haberse generado.')
add(why('Un lock con vencimiento en Redis más una cola ordenada: el "de a uno" no depende de cuántos procesos haya.',
        'Un <code>Semaphore(1)</code> en Java. Funciona con una sola réplica de la api y olvida la cola al reiniciar (<a href="#hilos-memoria">lo comparas después</a>).',
        'Si una pausa de más de 30&#8239;s congela al worker, el lease vence mientras sigue generando y otro puede empezar. El cobro no se duplica (paso 5), pero la CPU sí se reparte.'))
walk('sql', L + 'take.lua', rd(L + 'take.lua'), 'Entrega el siguiente trabajo si el turno está libre.', 'El worker.', 'Su owner y el lease.', 'El trabajo, o nada.', 'redis worker',
     ['Si el turno es mío, devolver otra vez mi trabajo.', 'Si es de otro, nada.', 'Sacar el primero de la cola.', 'Si nadie late por él, devolverle la reserva y pasar al siguiente.', 'Si está vivo, tomar el lock y marcarlo running.'],
     [('-- Toma', [('local lock', 'La respuesta perdida: mismo owner, mismo trabajo, plazo renovado.')]),
      ('while true do', [("'hb:' .. id) == 0", 'No se genera para quien ya se fue. La cola tiene como mucho 10, así que el bucle es corto.'), ("'PX', ARGV[2]", 'El lock lleva el id y el owner; el plazo de la reserva pasa a ser el del lease.')])])
walk('java', J + 'GenerationWorker.java', rd(J + 'GenerationWorker.java'), 'Un hilo que toma el turno, renueva, genera y reconcilia.', 'Spring, al arrancar.', 'Trabajos de la cola.', 'Respuestas y cobros en Redis.', 'worker redis ollama',
     ['Pedir turno; si no hay, dormir 200 ms.', 'Programar la renovación cada tercio del lease.', 'Generar.', 'Cobrar lo real, o cero si falló.', 'Reintentar el cierre si Redis no contesta.'],
     [('package', []),
      ('private final QuotaStore', [('randomUUID', 'El owner distingue a este proceso de cualquier otro, también de sí mismo antes de reiniciar.')]),
      ('  @Override', [('ofVirtual', 'El bucle casi siempre espera: un hilo virtual alcanza.')]),
      ('private void loop', [('catch (DataAccessException', 'Sin Redis no hay turno: espera 2&#8239;s en lugar de girar en vacío.')]),
      ('  /**', [('synchronized', 'Desde JDK 24, <code>synchronized</code> ya no fija el hilo virtual a su hilo de plataforma.')]),
      ('private void generate', [('scheduleAtFixedRate', 'Renovar en otro hilo: el del worker está bloqueado esperando a Ollama.'), ('r.inputTokens() + r.outputTokens()', 'Se cobra lo que informa Ollama, con el peso del modelo.'), ('catch (RuntimeException e) {', 'Sin respuesta no se cobra, falle lo que falle.')]),
      ('private void renew', []),
      ('private void settle', [('attempt == 5', 'Reintentar es seguro porque liquidar es idempotente (paso 5). Tras cinco intentos, cierra el barrido.')])])
entero('java', J + 'ModelClient.java', rd(J + 'ModelClient.java'), 'El modelo detrás de una interfaz.', 'El worker y las pruebas.', 'Modelo, prompt, maxTokens.', 'Texto y tokens contados.', 'worker ollama')
walk('java', J + 'OllamaClient.java', rd(J + 'OllamaClient.java'), 'Llama a /api/chat sin streaming.', 'El worker.', 'Modelo, prompt, maxTokens.', 'Texto, prompt_eval_count y eval_count.', 'ollama worker',
     ['Armar el cliente con 3 s para conectar y 180 s para leer.', 'Pedir la respuesta completa, sin razonamiento.', 'Devolver los tokens que Ollama contó.'],
     [('package', []),
      ('@Configuration', [('setReadTimeout', 'Sin timeout de lectura, una generación colgada retiene el turno para siempre: el lease se seguiría renovando.')]),
      ('return (model', [('"think", false', 'Qwen3 razona antes de contestar; apagado, la salida es la respuesta y cuesta menos.'), ('num_predict', 'El tope de salida: es lo que hace que la reserva cubra la salida.'), ('prompt_eval_count', 'Los tokens reales. Según la versión, un prefijo que ya está en caché puede no contarse (<a href="' + M19 + '#prefijo">19.6</a>): envía dos veces lo mismo y compara.')])])

# 5
paso('paso-cerrar', '5. Cerrar la reserva exactamente una vez')
add('<p>Pueden intentar cerrar la misma reserva el worker y el barrido. La marca de "ya liquidado" es salir del sorted set <code>reservations</code>: <code>ZREM</code> devuelve 1 a un solo llamador (<a href="' + M18 + '#una-vez">M18: reconciliar exactamente una vez</a>). Quién se queda con el dinero depende de dónde murió:</p>\n')
add(table(['Cómo termina', 'Estado', 'Se cobra'], [
    ['Generó', '<code>done</code>', 'Tokens reales × peso'],
    ['Ollama falló', '<code>failed</code>', '0'],
    ['Canceló o dejó de preguntar en la cola', '<code>cancelled</code>, <code>abandoned</code>', '0'],
    ['Esperó más de 10 minutos', '<code>expired</code>', '0'],
    ['El worker dejó de renovar mientras generaba', '<code>failed</code>', 'Toda la reserva: la CPU ya se gastó'],
]))
fg(7, seqdiag.seq('fa227', 'Dos cierres para la misma reserva', 'El barrido cierra la reserva vencida; cuando el worker lento llega, ZREM devuelve cero y no cobra otra vez.',
                  [('w', 'worker'), ('r', 'Redis'), ('s', 'barrido')],
                  [('note', 'w', 'pausa larga'), ('s', 'r', 'ZREM reservations 6f1c', 'req'), ('r', 's', '1: la cierro yo', 'res'), ('w', 'r', 'ZREM reservations 6f1c', 'req'), ('r', 'w', '0: ALREADY', 'res')]),
   'El primero que saca el id del conjunto cobra; el segundo no hace nada.')
add(why('Cobrar toda la reserva cuando el worker muere generando, y nada cuando nunca empezó.',
        'Devolver siempre: cualquiera que logre tumbar la api a mitad obtiene CPU gratis. Cobrar siempre: pagas por colas que no te atendieron.',
        'Una persona paga por una respuesta que no recibió. Es una decisión de producto; si prefieres devolver, es la línea <code>close(id, \'failed\', false)</code> de <code>sweep.lua</code>.'))
walk('sql', L + 'settle.lua', rd(L + 'settle.lua'), 'Cobra lo real, devuelve la diferencia y suelta el turno.', 'El worker.', 'Id, owner, estado, costo real y respuesta.', 'OK o ALREADY.', 'redis worker',
     ['Intentar sacar la reserva.', 'Si ya no estaba, solo soltar mi lock.', 'Sumar al saldo lo reservado menos lo real.', 'Guardar el resultado y liberar a la persona.'],
     [('-- Reconcilia', [("redis.call('ZREM'", 'La compuerta. Todo lo que mueve saldo está después.')]),
      ('local capacity', [('local delta', 'Positivo devuelve; negativo cobra de más y puede dejar el saldo en deuda.'), ("redis.call('GET'", 'Solo suelta el lock si sigue siendo suyo: podría ser ya de otro.')])])
walk('sql', L + 'sweep.lua', rd(L + 'sweep.lua'), 'Cierra reservas vencidas y trabajos sin latido.', 'El barrido, cada 5 s.', 'La cola y las reservas.', 'Cuántos murieron, vencieron y abandonaron.', 'redis worker',
     ['Para cada reserva con plazo vencido: si estaba generando, fallida sin devolver; si esperaba, devolver.', 'Para cada trabajo en la cola sin latido: abandonado y devuelto.'],
     [('-- Cierra', []),
      ('local function refund', [("if tokens then", 'Si la clave del saldo venció, el balde ya está lleno.'), ("'charged'", 'El trabajo dice cuánto se cobró, también cuando lo cerró el barrido.')]),
      ('-- 1)', [("'ZRANGEBYSCORE'", 'Solo las vencidas, de a 100: el script no puede alargarse sin límite.'), ("close(id, 'failed', false)", 'Estaba generando: no se devuelve.')]),
      ('-- 2)', [])])
entero('java', J + 'Sweeper.java', rd(J + 'Sweeper.java'), 'Corre sweep.lua cada 5 segundos.', 'El planificador de Spring.', 'Nada.', 'Métricas y una línea de log.', 'worker redis')
entero('sql', L + 'renew.lua', rd(L + 'renew.lua'), 'Alarga el lease solo si sigue siendo del que pregunta.', 'El worker.', 'Id, owner, duración.', '1 o 0.', 'redis')
entero('sql', L + 'cancel.lua', rd(L + 'cancel.lua'), 'Cancela un trabajo en la cola y devuelve la reserva.', 'DELETE /v1/jobs/{id}.', 'Id y usuario.', 'OK, NOT_FOUND o NOT_QUEUED.', 'redis api')

# 6
paso('paso-api', '6. La API: 429, 503 y la posición')
add('<p>El controlador traduce cada respuesta del script a un código HTTP con un cuerpo <code>application/problem+json</code>. Si Redis no contesta, la respuesta es 503: sin saldo que comprobar, no se admite a nadie (<i>fail closed</i>, <a href="' + M18 + '#cap-cuotas">CAP aplicado a una cuota</a>).</p>\n')
fg(8, compare('fa228', 'Fail closed contra fail open', 'Con Redis caído, admitir a todos deja la CPU sin control; rechazar con 503 la protege.',
              ['Admitir sin comprobar', 'Diez generaciones a la vez', 'Nadie paga lo que gasta'], ['503 con Retry-After: 5', 'La CPU queda protegida', 'Nadie entra hasta que vuelva'], 'Fail open', 'Fail closed'),
   'Qué se elige cuando el árbitro no responde.')
add(why('202 con un id y consultas cortas. El cliente ve su posición y cancelar es un <code>DELETE</code>.',
        'Dejar la conexión abierta hasta tener la respuesta: con la cola llena son minutos, y cualquier proxy del camino corta antes. SSE daría la posición sin preguntar (<a href="../modules/m17-api-streaming.html">M17</a>), con más piezas.',
        'Diez personas preguntando cada segundo son 10 requests por segundo de solo lectura. La posición puede llegar <code>null</code> si el worker tomó el trabajo mientras se armaba la respuesta.'))
walk('java', J + 'ApiController.java', rd(J + 'ApiController.java'), 'Los cuatro endpoints.', 'El gateway.', 'X-User y el cuerpo.', '202, 200, 204 o un problema.', 'api',
     ['Recortar maxTokens al tope.', 'Rutear y admitir.', 'Traducir el rechazo a 413 o 429.', 'Sin Redis, 503.'],
     [('package', []),
      ('/** X-User', []),
      ('@PostMapping', [('Math.min(body.maxTokens()', 'El cliente puede pedir menos que el tope, nunca más.')]),
      ('private ResponseEntity<Object> reject', [('CONTENT_TOO_LARGE', 'Sin <code>Retry-After</code>: esperar no lo arregla.')]),
      ('@GetMapping("/jobs/{id}")', [('store.view(id, user)', 'El trabajo de otra persona es un 404, no un 403: no se confirma que existe.')]),
      ('@GetMapping("/me")', [('@ExceptionHandler(DataAccessException', 'Cualquier fallo de Redis, en cualquier endpoint, cae aquí.')]),
      ('private static ResponseEntity<Object> problem', [])])
walk('java', J + 'Metrics.java', rd(J + 'Metrics.java'), 'Las métricas del sistema.', 'La api, el worker y el barrido.', 'Eventos.', 'Contadores, un timer y un gauge.', 'api worker prometheus',
     ['Un gauge con el largo de la cola.', 'Contadores de admisiones, tokens, ajustes y barridos.', 'Un histograma de la duración de cada generación.'],
     [('package', [('Gauge.builder', 'Se lee en cada recolección. Sin Redis, el valor sale como <code>NaN</code>.')]),
      ('public void admission', [('publishPercentileHistogram', 'Cubetas, para calcular percentiles en Prometheus.')]),
      ('/** Unidades', [])])
entero('java', J + 'CuotasApplication.java', rd(J + 'CuotasApplication.java'), 'El arranque.', 'Java.', 'Nada.', 'La aplicación.', 'api worker')
entero('java', J + 'Props.java', rd(J + 'Props.java'), 'Los números del sistema, con tipo.', 'Todas las clases.', 'application.yaml.', 'Un record.', 'api worker')
entero('yaml', 'api/src/main/resources/application.yaml', rd('api/src/main/resources/application.yaml'), 'Cuotas, plazos y modelos.', 'Spring.', 'Variables de entorno.', 'Propiedades.', 'api worker')

# 7
paso('paso-gateway', '7. El gateway: la clave se cambia por un nombre')
add('<p>El gateway compara la clave en tiempo constante, borra cualquier <code>X-User</code> que mande el cliente y pone el suyo. Sin eso, bastaría con escribir <code>X-User: ana</code> para gastar su cuota (<a href="../modules/m03-balanceo-gateways.html">M03</a>).</p>\n')
fg(9, flow('fa229', 'Lo que el gateway le hace a la request', 'Llega con Authorization; se valida; se borran Authorization y X-User del cliente; se agrega X-User propio.',
           [('Bearer clave', 'del cliente'), ('Validar', 'tiempo constante'), ('Borrar', 'Authorization y X-User'), ('X-User: ana', 'hacia la api')], 'edge'),
   'La identidad la escribe el gateway, nunca el cliente.')
add(why('Una clave por persona en una variable de entorno: suficiente para diez, y la api no ve ninguna clave.',
        'Usuarios con contraseña y sesiones (es A12) u OAuth (A13): mucho más código para aprender otra cosa.',
        'Cambiar una clave exige reiniciar el gateway, y una clave filtrada vale hasta entonces.'))
walk('java', 'gateway/src/main/java/lab/gateway/ApiKeyFilter.java', rd('gateway/src/main/java/lab/gateway/ApiKeyFilter.java'), 'Autentica /v1/ y escribe X-User.', 'Spring Cloud Gateway, en cada request.', 'Authorization.', '401, o la request con X-User.', 'gateway',
     ['Leer las claves al arrancar.', 'Para /v1/, buscar de quién es la clave.', 'Quitar lo que venga del cliente y poner X-User.'],
     [('package', []),
      ('public ApiKeyFilter', [('p[1].length() >= 16', 'Las claves cortas se ignoran; si no queda ninguna, no arranca.')]),
      ('public Mono<Void> filter', [('h.remove("X-User")', 'Se borra siempre, también en las rutas sin autenticación.')]),
      ('Optional<String> userFor', [('MessageDigest.isEqual', 'Comparación en tiempo constante, y sin cortar en la primera coincidencia.')])])
entero('java', 'gateway/src/main/java/lab/gateway/GatewayApplication.java', rd('gateway/src/main/java/lab/gateway/GatewayApplication.java'), 'El arranque.', 'Java.', 'Nada.', 'El gateway.', 'gateway')
entero('yaml', 'gateway/src/main/resources/application.yaml', rd('gateway/src/main/resources/application.yaml'), 'La ruta hacia la api y el puerto de actuator.', 'Spring.', 'API_URL y LAB_KEYS.', 'Propiedades.', 'gateway')

# 8
paso('paso-arranque', '8. La página, los scripts y el primer arranque')
add('<p>Una página mínima muestra la posición preguntando cada segundo. La respuesta del modelo se pinta con <code>textContent</code>: es texto que no controlas.</p>\n')
S = 'api/src/main/resources/static/'
entero('html', S + 'index.html', rd(S + 'index.html'), 'El formulario.', 'El navegador.', 'Tu clave y la pregunta.', 'La cola, en pantalla.', 'cliente')
entero('javascript', S + 'app.js', rd(S + 'app.js'), 'Envía, pregunta cada segundo y cancela.', 'index.html.', 'Las respuestas de la API.', 'Posición y respuesta.', 'cliente')
entero('text', S + 'style.css', rd(S + 'style.css'), 'Lo mínimo para leerlo en claro y en oscuro.', 'index.html.', 'Nada.', 'Nada.', 'cliente')
entero('bash', 'scripts/lib.sh', rd('scripts/lib.sh'), 'Funciones para pedir, ver y consultar el saldo.', 'Los demás scripts.', 'La clave desde .env.', 'La respuesta, el código y Retry-After.', 'cliente')
entero('bash', 'scripts/pedir.sh', rd('scripts/pedir.sh'), 'Envía un prompt y sigue la posición.', 'Tú.', 'Persona y prompt.', 'Cada estado y el saldo antes y después.', 'cliente')
add(code('bash', '# Copia las claves y cambia cada valor (openssl rand -hex 16)\ncp .env.example .env\n\nmvn -f api/pom.xml -DskipTests package\nmvn -f gateway/pom.xml -DskipTests package\n\ndocker compose up -d --build --wait\ndocker compose exec ollama ollama pull qwen3:0.6b\ndocker compose exec ollama ollama pull qwen3:1.7b\n\nbash scripts/pedir.sh ana "Di hola en una frase"'))
add('<p>Tiene que aparecer un 202 con <code>"reserved":281</code> y <code>"position":1</code>, después uno o más estados <code>running</code> y al final <code>done</code>, con <code>charged</code> igual a <code>inputTokens + outputTokens</code> (el modelo chico pesa 1). La página está en <code>http://localhost:8080</code>. Anota: <code>charged</code> ______, segundos ______.</p>\n')
add(errs([('LAB_KEYS necesita usuario:clave con claves de 16 o más', 'El gateway no arranca: no copiaste <code>.env.example</code> como <code>.env</code>, o tus claves son cortas. Míralo con <code>docker compose logs gateway</code>.'),
          ('"state":"failed"', 'Casi siempre falta descargar el modelo. Míralo con <code>docker compose logs api</code> y corre los dos <code>ollama pull</code>.'),
          ('failed to compute cache key: "/target/cuotas-api.jar": not found', 'Construiste la imagen sin compilar: corre los dos <code>mvn package</code>.'),
          ('HTTP 401', 'La clave del script no coincide con la que leyó el gateway. Tras cambiar <code>.env</code>, <code>docker compose up -d gateway</code>.')]))
