# Decisiones, comprobación, hilos, repositorio y conectar.
add('<h2 id="decisiones">Decisiones guiadas</h2>\n')
add('<p>Ocho decisiones de esta guía, con las opciones que parecían razonables. Las explicaciones vuelven a la idea de cada una.</p>\n')
add(predict('a22-cuotas'))

T = 'api/src/test/java/lab/cuotas/'
add('<h2 id="comprueba">Cómo comprobar que funciona</h2>\n')
add('<h3 id="comprueba-pruebas">Las pruebas</h3>\n')
add('<p>Usan un Redis de verdad en un contenedor (los scripts Lua no se pueden probar con un doble) y un modelo falso, así que no necesitan Ollama ni descargan modelos. Necesitan Docker encendido.</p>\n')
fg(10, flow('fa2210', 'Qué prueba cada archivo', 'RouterTest sin Docker; QuotaStoreTest los scripts; WorkerTest el ciclo con modelo falso; ApiTest los códigos HTTP.',
            [('RouterTest', 'la cuenta'), ('QuotaStoreTest', 'los scripts Lua'), ('WorkerTest', 'generar y cobrar'), ('ApiTest', '202, 429, 404')]),
   'De lo que no necesita nada a lo que necesita Redis.')
for f, que in [('TestRedis', 'Un Redis 8.12 para las pruebas.'), ('RouterTest', 'La cuenta de la reserva y el umbral.'),
               ('QuotaStoreTest', 'Admisión, rechazos, cierres y plazos.'), ('WorkerTest', 'El ciclo completo con un modelo de guion.'),
               ('ApiTest', 'Los códigos y las cabeceras.')]:
    entero('java', T + f + '.java', rd(T + f + '.java'), que, '<code>mvn verify</code>.', 'Nada.', 'Verde o rojo.', 'api worker redis')
g = 'gateway/src/test/java/lab/gateway/ApiKeyFilterTest.java'
entero('java', g, rd(g), 'Que la clave diga quién eres.', '<code>mvn verify</code>.', 'Nada.', 'Verde o rojo.', 'gateway')
add(code('bash', 'mvn -f api/pom.xml verify\nmvn -f gateway/pom.xml verify'))
add('<p>Las dos tienen que terminar en <code>BUILD SUCCESS</code>. <code>verify</code> incluye las pruebas de <a href="#hilos">la versión con hilos</a>: copia esos archivos antes, o las clases que faltan no compilan.</p>\n')

add('<h3 id="comprueba-diez">Diez a la vez</h3>\n')
entero('bash', 'scripts/diez.sh', rd('scripts/diez.sh'), 'Diez personas piden al mismo tiempo.', 'Tú.', 'Las diez claves.', 'Diez respuestas y la cola.', 'cliente')
add(code('bash', 'bash scripts/diez.sh'))
add('<p>Cada quien recibe un 202 con su posición en la cola (dos pueden ver la misma si el worker tomó un trabajo entre una admisión y otra), o un <code>queue_full</code> si la cola ya tenía 10. Como nadie pregunta después, a los 15&#8239;s los que esperaban quedan <code>abandoned</code> y recuperan su reserva. En <code>http://localhost:9090</code> consulta <code>cuotas_queue_depth</code>, <code>cuotas_admissions_total</code> y <code>cuotas_swept_total</code>.</p>\n')


def falla(sid, n, titulo, figura, script, que, pasa, importa):
    add(f'<h3 id="{sid}">Falla {n}: {titulo}</h3>\n')
    fg(10 + n, figura[0], figura[1])
    entero('bash', script, rd(script), que, 'Tú.', '.env y el laboratorio arriba.', 'Lo que se describe abajo.', 'redis worker')
    add(code('bash', 'bash ' + script))
    add(f'<p><b>Qué tiene que pasar.</b> {pasa}</p>\n<p><b>Por qué importa.</b> {importa}</p>\n')


falla('falla-muerte', 1, 'la api muere con una reserva abierta',
      (seqdiag.seq('fa2211', 'La api muere generando', 'Ana pide, el worker toma el trabajo, el proceso muere; el lease vence y el barrido del proceso nuevo cierra la reserva como fallida.',
                   [('c', 'ana'), ('w', 'api y worker'), ('r', 'Redis')],
                   [('c', 'w', 'POST /v1/jobs', 'req'), ('w', 'r', 'take', 'req'), ('cut', 'docker compose kill api'), ('note', 'r', 'lock:gen vence a los 30 s'), ('w', 'r', 'sweep (proceso nuevo)', 'req'), ('r', 'w', 'died=1', 'res')]),
       'Nadie suelta nada: el lease vence y el barrido lo encuentra.'),
      'scripts/matar.sh', 'Pide, mata la api, la levanta y espera.',
      'La primera lista de reservas muestra el id con su plazo; la segunda sale vacía y <code>GET lock:gen</code> no devuelve nada. El trabajo queda en <code>failed</code> con <code>charged</code> 291, la reserva entera (35 de entrada estimada más 256), y en el log aparece <code>Barrido: Swept[died=1, …]</code>. El saldo, en cambio, ya estará en 4000: en 45&#8239;s la recarga repuso hasta 450 unidades. Si la generación terminó antes de los 2&#8239;s, verás <code>done</code>: repite con un prompt más largo.',
      'Sin plazo, esa reserva quedaría apartada para siempre y <code>active:ana</code> la dejaría fuera una hora.')

falla('falla-abandono', 2, 'alguien abandona la cola',
      (flow('fa2212', 'Abandono en la cola', 'Beto entra a la cola, no pregunta, su latido vence a los 15 segundos y el barrido le devuelve la reserva.',
            [('Beto en cola', 'paga 281'), ('Silencio', 'hb vence: 15 s'), ('Barrido', 'cada 5 s'), ('Abandonado', 'recupera 281')], 'queue'),
       'El latido es la señal de que todavía hay alguien esperando.'),
      'scripts/abandono.sh', 'Ocupa el turno con ana y encola a beto sin volver a preguntar.',
      'El saldo de beto baja de 4000 a unas 3719. A los 22&#8239;s la cola ya no tiene su id y el saldo vuelve a 4000. Sin la devolución estaría cerca de 3939 (3719 más 22 × 10 de recarga). Si la generación de ana terminó antes de 15&#8239;s, a beto le llegó el turno y verás su trabajo generado: alarga el prompt de ana.',
      'Sin esto, la CPU genera respuestas que nadie va a leer mientras otros esperan.')

falla('falla-redis', 3, 'Redis deja de contestar',
      (seqdiag.seq('fa2213', 'Redis en pausa', 'La api manda admit, Redis está pausado, la api responde 503; al reanudar, Redis puede ejecutar el comando que ya tenía en el socket.',
                   [('c', 'ana'), ('a', 'api'), ('r', 'Redis')],
                   [('note', 'r', 'en pausa'), ('c', 'a', 'POST /v1/jobs', 'req'), ('a', 'r', 'EVALSHA admit', 'req'), ('a', 'c', '503, Retry-After 5', 'fail'), ('note', 'r', 'se reanuda'), ('note', 'r', '¿ejecuta admit?')]),
       'Un timeout no dice si el comando se ejecutó.'),
      'scripts/sin-redis.sh', 'Pausa Redis, pide y lo reanuda.',
      'La petición tarda unos segundos (el timeout es de 2&#8239;s) y contesta 503 con <code>Retry-After=5</code>. Después de reanudar, mira las dos líneas finales: el comando ya podía estar en el socket, y en ese caso Redis lo ejecuta al volver. Entonces aparece un trabajo que ana cree que no se creó, se genera y se cobra. Anota qué viste: ______.',
      'Un 503 dice "no sé", no "no pasó". Para reintentar sin duplicar haría falta una clave de idempotencia (<a href="../modules/m02-apis.html#idempotencia">M02</a>); aquí el límite lo pone "una petición por persona". Además, si la pausa supera los 15&#8239;s, todos los que esperaban quedan abandonados al volver.')

falla('falla-larga', 4, 'la respuesta cuesta más que la reserva',
      (compare('fa2214', 'Estimación contra realidad', 'Mil dígitos se estiman como 255 tokens más 20, pero un tokenizer que separa dígitos cuenta al menos mil.',
               ['1020 caracteres / 4 + 20', 'Entrada estimada: 275', 'Reserva: (275 + 256) x 3 = 1593'], ['Un token por dígito', 'Entrada real: más de 1000', 'Cobro: más de 3000'], 'Lo reservado', 'Lo que cuesta'),
       'La estimación por caracteres se queda corta con los dígitos.'),
      'scripts/larga.sh', 'Pide con mil dígitos en el prompt.',
      f'El 202 trae <code>"reserved":1593</code>. La familia Qwen separa los números dígito por dígito {DOC} (informe técnico de Qwen, arXiv 2309.16609), así que <code>inputTokens</code> tiene que superar 1000 y <code>charged</code>, que es (entrada + salida) × 3, pasar de 3000. El saldo final baja por lo cobrado, no por lo reservado, y si no alcanza queda negativo hasta que la recarga lo devuelve. Anota <code>inputTokens</code>: ______ y <code>charged</code>: ______.',
      'La reserva es una apuesta. Si la estimación falla seguido, una persona puede gastar más que su cuota; se corrige contando con el tokenizer del modelo o reservando con más margen.')
add('<p>La otra forma de pasarse es en <b>tiempo</b>: una generación que dura más que el lease de 30&#8239;s. Ahí no falla nada, porque el worker renueva cada 10; la prueba <code>renovarAlargaElPlazo</code> lo comprueba.</p>\n')

H = 'api/src/main/java/lab/cuotas/hilos/'
add('<h2 id="hilos">La versión con hilos</h2>\n')
add('<p>Todo lo anterior deja la coordinación en Redis. Aquí haces la misma puerta dentro de un proceso, con los tipos de <code>java.util.concurrent</code>, para ver qué resolvía Redis por ti. Son archivos nuevos en un paquete aparte: la aplicación no cambia. La teoría está en la guía AH "Hilos en Java"; aquí van las fallas que tocan a una cuota.</p>\n')

add('<h3 id="hilos-carrera">Diez a la vez contra el mismo saldo</h3>\n')
fg(15, seqdiag.seq('fa2215', 'Leer y después escribir', 'Dos hilos leen 4000, los dos cobran 1000 y escriben 3000: un cobro se pierde.',
                   [('a', 'hilo A'), ('s', 'saldo'), ('b', 'hilo B')],
                   [('a', 's', 'leo 4000', 'req'), ('b', 's', 'leo 4000', 'req'), ('a', 's', 'escribo 3000', 'fail'), ('b', 's', 'escribo 3000', 'fail')]),
   'Dos ventas, un solo cobro: la actualización perdida.')
for f, que in [('Balance', 'La interfaz común.'), ('NaiveBalance', 'La versión rota, para verla fallar.'), ('AtomicBalance', 'La versión con compareAndSet.')]:
    entero('java', H + f + '.java', rd(H + f + '.java'), que, 'MemoryGate y las pruebas.', 'Un costo.', 'Si alcanzó.', 'worker')
add('<p>Con diez hilos y una <code>CyclicBarrier</code> que los junta entre la lectura y la escritura, <code>NaiveBalance</code> acepta los diez y deja 3000. <code>AtomicBalance</code> acepta cuatro y deja 0: cuatro cobros de 1000 son todo lo que había.</p>\n')

add('<h3 id="hilos-memoria">La puerta en memoria</h3>\n')
walk('java', H + 'MemoryGate.java', rd(H + 'MemoryGate.java'), 'Admisión, cola, turno y cierre sin Redis.', 'Las pruebas.', 'Persona, costo y la generación.', 'DONE, BUSY, NO_QUOTA o TIMEOUT.', 'api worker',
     ['Marcar a la persona como activa.', 'Reservar.', 'Esperar el turno con plazo.', 'Generar.', 'Soltar el turno y devolver la diferencia, pase lo que pase.'],
     [('package', []),
      ('public class MemoryGate', [('new Semaphore(1, true)', 'Justo: atiende en orden de llegada.')]),
      ('  /** generation', [('!active.add(user)', '<code>add</code> de un set concurrente es el "mira y marca" en un paso.'), ('tryAcquire', 'Esperar con plazo: el equivalente del vencimiento en la cola.'), ('} finally {', 'El equivalente del barrido es un <code>finally</code>. Si el proceso muere, no corre, y el saldo se pierde con la memoria.')]),
      ('  /** 1 es', [])])
fg(16, compare('fa2216', 'En memoria contra en Redis', 'La versión en memoria es más corta pero se pierde al reiniciar y no se comparte entre réplicas.',
               ['Semaphore y sets', 'Sin red ni serialización', 'Al reiniciar se pierde todo', 'Dos réplicas: dos colas'], ['Scripts Lua y claves', 'Un viaje de red por decisión', 'Sobrevive al reinicio', 'Una cola para todas'], 'En el proceso', 'En Redis', False),
   'La misma lógica; lo que cambia es dónde vive el estado.')
add('<p>La posición aquí es aproximada: entrar a la lista y pedir el semáforo son dos pasos, así que bajo carga el orden de una puede no ser el del otro. En Redis, <code>INCR</code> y <code>ZADD</code> van en el mismo script.</p>\n')

add('<h3 id="hilos-deadlock">El deadlock de esperar con un lock tomado</h3>\n')
fg(17, seqdiag.seq('fa2217', 'Espera circular', 'Ana tiene el turno y beto tiene el lock de las cuentas. Ana pide el lock y beto pide el turno: ninguno avanza.',
                   [('a', 'ana'), ('t', 'turno'), ('l', 'lock'), ('b', 'beto')],
                   [('a', 't', 'toma', 'req'), ('b', 'l', 'toma', 'req'), ('a', 'l', 'pide: espera a beto', 'fail'), ('b', 't', 'pide: espera a ana', 'fail')]),
   'Cada uno tiene lo que el otro espera: las cuatro condiciones de Coffman.')
entero('java', H + 'LockedGate.java', rd(H + 'LockedGate.java'), 'La puerta mal hecha, para provocar el bloqueo.', 'La prueba.', 'Un costo y una generación.', 'Nada: se queda colgada.', 'worker')
add('<p>El arreglo es el de <code>MemoryGate</code>: no esperar el turno con ningún lock tomado.</p>\n')

add('<h3 id="hilos-pruebas">Las pruebas de concurrencia</h3>\n')
entero('java', T + 'hilos/HilosTest.java', rd(T + 'hilos/HilosTest.java'), 'La carrera, el de a uno, el plazo y el deadlock.', '<code>mvn verify</code>.', 'Nada.', 'Verde o rojo.', 'worker')
entero('java', T + 'RedisConcurrencyTest.java', rd(T + 'RedisConcurrencyTest.java'), 'Los mismos cruces contra los scripts Lua.', '<code>mvn verify</code>.', 'Nada.', 'Verde o rojo.', 'redis')
add(code('bash', "mvn -f api/pom.xml test -Dtest='HilosTest,RedisConcurrencyTest'"))
add('<p>Todas en verde: diez peticiones de ana cobran una, diez personas reciben las posiciones 1 a 10, diez workers toman un solo trabajo y diez cierres cobran una vez. En Java no hay un solo lock para eso.</p>\n')

add('<h2 id="limitaciones">Limitaciones</h2>\n')
add('<ul>\n<li>La respuesta llega entera al final: no hay streaming.</li>\n<li>Una sola cola para todos, sin prioridades ni reparto justo más allá de una petición por persona (<a href="' + M18 + '#justicia">18.6</a>).</li>\n<li>El prompt y la respuesta quedan en Redis una hora, sin cifrar.</li>\n<li>Con Redis en modo <code>everysec</code>, una caída puede perder el último segundo de cobros.</li>\n<li>El worker vive dentro de la api: reiniciar una reinicia al otro.</li>\n</ul>\n')

add(repo_box('a22', 'Sube el proyecto a un repositorio propio, por ejemplo <code>a22-cuotas</code>, y pega aquí el enlace. Antes de subirlo, comprueba que <code>git status</code> no muestre <code>.env</code>.', [
    ('verify', 'Las pruebas de los dos proyectos pasan con <code>mvn verify</code>.'),
    ('pedir', 'Viste la reserva de 281 y el cobro real de una respuesta.'),
    ('diez', 'Con diez a la vez, cada quien tuvo su posición y los que no preguntaron recuperaron su saldo.'),
    ('muerte', 'Mataste la api a mitad y la reserva se cerró sola.'),
    ('abandono', 'Un abandono en la cola devolvió la reserva.'),
    ('redis', 'Con Redis pausado recibiste 503 y anotaste qué quedó al volver.'),
    ('larga', 'Una respuesta costó más que su reserva y anotaste los dos números.'),
    ('hilos', 'Viste vender de más a <code>NaiveBalance</code> y colgarse a <code>LockedGate</code>.')]))

add(connect([
    ('Con A10, circuit breaker', 'Ollama es una dependencia lenta que puede fallar. El breaker de A10 alrededor del <code>ModelClient</code> evita que el worker consuma la cola a base de timeouts.'),
    ('Con A14, observabilidad', 'Las métricas de aquí salen en formato Prometheus. Con lo de A14 les pones un tablero y una alerta sobre el largo de la cola.'),
    ('Con A12 o A13, sesiones y OAuth', 'El gateway ya traduce una credencial a <code>X-User</code>. Cambiar de dónde sale ese nombre no toca la cuota.'),
    ('Con A09, colas', 'Aquí la cola es un sorted set porque necesitas la posición y cancelar en el medio. Compárala con la cola de A09 y anota qué te da cada una.')]))
