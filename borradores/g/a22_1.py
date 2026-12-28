# Excusa, endpoints, dependencias e infraestructura.
add(objectives([
    'Reservar tokens antes de generar y reconciliar después, con un script Lua que no se puede partir.',
    'Dar el turno de a una generación y decirle a cada quien su posición.',
    'Contestar 429 con un <code>Retry-After</code> que sale de una cuenta, y 503 cuando no puedes comprobar la cuota.',
    'Elegir entre un modelo chico y uno mediano según el largo del prompt, y cobrar distinto.',
    'Provocar cuatro fallas y saber qué devuelve el sistema en cada una.',
]))

add('<h2 id="excusa">La excusa</h2>\n')
add('<p>Un grupo de diez personas comparte una máquina sin GPU con Ollama. Cada respuesta larga ocupa la CPU durante un buen rato, y dos a la vez no van al doble de rápido: se reparten los mismos núcleos. La flota de verdad tiene el mismo problema con más ceros, y lo resuelven tres piezas que ya viste: la <a href="' + M18 + '#reservar">cuota que se reserva y se reconcilia</a> (M18), el <a href="' + M19 + '#elegir">router que elige quién atiende</a> (M19) y la cola que hace esperar en orden (<a href="' + M18 + '#admision">admission control</a>).</p>\n')
add('<p>Aquí las construyes en chico: una sola CPU, dos modelos y diez claves. Todo lo que se guarda vive en Redis, y el saldo nunca se lee y se escribe en dos viajes.</p>\n')

W, H = 770, 330
b = [box(16, 40, 110, 56, 'Navegador', 'o curl', 'client', 'cliente'),
     box(184, 40, 120, 56, 'gateway', ':8080', 'edge', 'gateway'),
     box(366, 40, 120, 56, 'api', ':8081', 'service', 'api'),
     box(366, 160, 120, 56, 'worker', '1 hilo', 'service', 'worker'),
     box(560, 100, 130, 60, 'Redis', 'saldos y cola', 'cache', 'redis'),
     box(560, 220, 130, 60, 'Ollama', '2 modelos', 'gpu', 'ollama'),
     box(184, 220, 120, 56, 'Prometheus', ':9090', 'external', 'prometheus'),
     edge('fa221', 'M126 68 H180'), pin(1, 154, 56),
     edge('fa221', 'M304 68 H362'), pin(2, 334, 56),
     edge('fa221', 'M486 68 L556 116'), pin(3, 530, 80),
     edge('fa221', 'M486 188 L556 144'), pin(4, 530, 182),
     edge('fa221', 'M486 204 L556 240'), pin(5, 530, 212),
     edge('fa221', 'M304 232 L362 98', True), pin(6, 324, 164),
     text(16, 310, 'La api y el worker son el mismo proceso de Spring Boot; se dibujan aparte porque hacen cosas distintas.', 'dg-tiny')]
fg(1, svg('fa221', W, H, 'La arquitectura de A22',
          'El navegador llama al gateway, que valida la clave y reenvía a la api. La api escribe en Redis. El worker, dentro del mismo proceso, toma de Redis el siguiente trabajo y llama a Ollama. Prometheus recoge las métricas.',
          ''.join(b)), 'Las piezas y sus flechas. Los números son los de la tabla de abajo.', True)
add(table(['#', 'De → a', 'Protocolo y formato', 'Ejemplo', 'Con qué permiso'], [
    ['1', 'navegador → gateway', 'HTTP, JSON', '<code>POST /v1/jobs</code>', 'Clave personal en <code>Authorization: Bearer</code>'],
    ['2', 'gateway → api', 'HTTP, JSON', '<code>X-User: ana</code>', 'Solo dentro de la red de compose'],
    ['3', 'api → Redis', 'RESP, scripts Lua', '<code>EVALSHA admit</code>', 'Red interna'],
    ['4', 'worker → Redis', 'RESP, scripts Lua', '<code>take</code>, <code>renew</code>, <code>settle</code>', 'Red interna'],
    ['5', 'worker → Ollama', 'HTTP, JSON', '<code>POST /api/chat</code>', 'Red interna'],
    ['6', 'Prometheus → api y gateway', 'HTTP, texto', '<code>GET /actuator/prometheus</code>', 'El puerto de actuator del gateway no se publica'],
]))
add('<p>Fuera de tu máquina no sale ningún prompt: el modelo corre en el contenedor de Ollama. Al host solo se publican el gateway y Prometheus, los dos en <code>127.0.0.1</code>. La api confía en <code>X-User</code> porque nadie de fuera llega a ella.</p>\n')

add('<h3 id="excusa-viaje">El viaje, por adelantado</h3>\n')
fg(2, seqdiag.seq('fa222', 'Una petición de punta a punta',
                  'El cliente envía el prompt, la api reserva en Redis y responde 202; el worker toma el trabajo, llama al modelo y reconcilia; el cliente pregunta hasta que está listo.',
                  [('c', 'Cliente'), ('a', 'api'), ('r', 'Redis'), ('w', 'worker'), ('o', 'Ollama')],
                  [('c', 'a', 'POST /v1/jobs', 'req'), ('a', 'r', 'admit: reserva y encola', 'req'), ('a', 'c', '202, id y posición', 'res'),
                   ('w', 'r', 'take', 'req'), ('w', 'o', 'generar', 'req'), ('c', 'a', 'GET /v1/jobs/{id}', 'req'),
                   ('a', 'c', 'running', 'res'), ('o', 'w', 'texto y tokens reales', 'res'), ('w', 'r', 'settle: cobra lo real', 'req'),
                   ('c', 'a', 'GET /v1/jobs/{id}', 'req'), ('a', 'c', 'done y respuesta', 'res')]),
   'La petición responde enseguida con un id. Generar ocurre aparte, y el cliente pregunta.')

add('<h2 id="endpoints">Los endpoints</h2>\n')
add('<p>Cuatro, todos con <code>Authorization: Bearer &lt;tu clave&gt;</code>. El trabajo es un recurso: se crea, se consulta y se puede cancelar mientras espera (como los recursos de larga duración de <a href="../modules/m02-apis.html">M02</a>).</p>\n')


def endpoint(method, path, desc, req, resp, codes):
    lis = '\n'.join(f'      <li><span class="st st--{c[0]}xx">{c}</span><span>{t}</span></li>' for c, t in codes)
    r = f'    <p class="ep-sec">Request</p>\n{code("json", req)}' if req else ''
    add(f'<div class="endpoint">\n  <div class="ep-head">\n    <span class="ep-method" data-m="{method}">{method}</span>\n'
        f'    <code class="ep-path">{path}</code>\n    {REF}\n  </div>\n  <p class="ep-desc">{desc}</p>\n  <div class="ep-body">\n'
        f'{r}    <p class="ep-sec">Respuesta</p>\n{resp}    <p class="ep-sec">Códigos de respuesta</p>\n'
        f'    <ul class="ep-responses">\n{lis}\n    </ul>\n  </div>\n</div>\n')


endpoint('POST', '/v1/jobs', 'Reserva la cuota y encola el prompt.',
         '{ "prompt": "Di hola en una frase", "maxTokens": 256 }',
         code('json', '{ "id": "6f1c…", "model": "qwen3:0.6b", "reserved": 281, "remaining": 3719, "position": 1 }'),
         [('202', 'En la cola. <code>Location</code> apunta al trabajo.'), ('400', 'Prompt vacío, de más de 4000 caracteres, o <code>maxTokens</code> fuera de 1 a 1024.'),
          ('401', 'Clave ausente o desconocida (la contesta el gateway).'), ('413', 'La petición cuesta más que el balde entero: esperar no sirve.'),
          ('429', '<code>code</code> vale <code>no_quota</code>, <code>busy</code> o <code>queue_full</code>, con <code>Retry-After</code>.'),
          ('503', 'Redis no contesta: no se puede comprobar la cuota.')])
endpoint('GET', '/v1/jobs/{id}', 'Estado, posición y resultado. Preguntar mantiene vivo el trabajo en la cola.', None,
         code('json', '{ "id": "6f1c…", "state": "done", "position": null, "model": "qwen3:0.6b",\n  "reserved": 281, "charged": …, "inputTokens": …, "outputTokens": …, "answer": "…" }'),
         [('200', '<code>queued</code>, <code>running</code>, <code>done</code>, <code>failed</code>, <code>cancelled</code>, <code>abandoned</code> o <code>expired</code>.'),
          ('404', 'No existe, venció (1 hora) o no es tuyo.')])
endpoint('DELETE', '/v1/jobs/{id}', 'Cancela un trabajo que todavía espera y devuelve toda la reserva.', None,
         '<p>Sin cuerpo.</p>\n', [('204', 'Cancelado.'), ('404', 'No existe o no es tuyo.'), ('409', 'Ya está generando o ya terminó.')])
endpoint('GET', '/v1/me', 'Cuánto te queda, con la recarga hasta ahora.', None,
         code('json', '{ "user": "ana", "remaining": 4000, "capacity": 4000, "refillPerSecond": 10 }'),
         [('200', 'Tu saldo en unidades. Puede ser negativo si una respuesta costó más de lo reservado.')])

add('<h2 id="dependencias">Dependencias</h2>\n')
add(f'<p>Son dos proyectos de Maven, <code>api/</code> y <code>gateway/</code>, con Java 25 y Spring Boot 4.2.1; el gateway usa además Spring Cloud 2026.0.1 (Gateway 5.1.1). Versiones comprobadas en Maven Central y Docker Hub el 28 de diciembre de 2026. {DOC}</p>\n')
add(table(['Dependencia', 'Para qué'], [
    ['<code>spring-boot-starter-webmvc</code> (api)', 'Los endpoints, sobre hilos virtuales.'],
    ['<code>spring-boot-starter-validation</code>', '<code>@NotBlank</code>, <code>@Size</code> y <code>@Max</code> en el cuerpo.'],
    ['<code>spring-boot-starter-data-redis</code>', 'Lettuce y <code>RedisScript</code> para los scripts Lua.'],
    ['<code>spring-boot-starter-actuator</code> y <code>micrometer-registry-prometheus</code>', 'Salud y métricas en formato Prometheus.'],
    ['<code>spring-boot-starter-webmvc-test</code>, <code>spring-boot-testcontainers</code>, <code>testcontainers-junit-jupiter</code> (test)', 'MockMvc y un Redis de verdad en las pruebas.'],
    ['<code>spring-cloud-starter-gateway-server-webflux</code> (gateway)', 'Rutas y el filtro que cambia la clave por <code>X-User</code>.'],
]))
entero('xml', 'api/pom.xml', rd('api/pom.xml'), 'Declara las dependencias de la api.', 'Maven.', 'Nada.', 'target/cuotas-api.jar.', 'api worker')
entero('xml', 'gateway/pom.xml', rd('gateway/pom.xml'), 'Declara las dependencias del gateway.', 'Maven.', 'Nada.', 'target/cuotas-gateway.jar.', 'gateway')

add('<h2 id="infraestructura">La infraestructura</h2>\n')
add('<p>Necesitas un JDK 25, Maven, Docker con Compose, <code>curl</code> 7.83 o más nuevo y, en Windows, Git Bash para los scripts. Los dos modelos pesan 523&#8239;MB y 1.36&#8239;GB (el tamaño de la capa de pesos en el registro de Ollama), así que la primera descarga tarda.</p>\n')
add(code('text', 'a22-cuotas/\n├── compose.yaml\n├── .env.example      (cópialo como .env)\n├── .gitignore\n├── api/              (Dockerfile, pom.xml, src/)\n├── gateway/          (Dockerfile, pom.xml, src/)\n├── prometheus/prometheus.yml\n└── scripts/'))
walk('yaml', 'compose.yaml', rd('compose.yaml'), 'Levanta Redis, Ollama, la api, el gateway y Prometheus.', 'Tú, con <code>docker compose</code>.', '.env con las claves.', 'Cinco contenedores, cada uno con healthcheck.', 'redis ollama api gateway prometheus',
     ['Redis guarda en disco y no desaloja claves.', 'Ollama atiende una generación a la vez y mantiene dos modelos cargados.', 'La api espera a los dos; el gateway espera a la api.', 'Al host solo salen 8080 y 9090, en 127.0.0.1.'],
     [('name:', [('command:', '<code>appendonly</code> conserva saldos y reservas tras un reinicio; con <code>everysec</code> puedes perder el último segundo. <code>noeviction</code> hace que Redis falle al llenarse en lugar de borrar saldos en silencio.')]),
      ('  ollama:', [('OLLAMA_NUM_PARALLEL', 'Segunda defensa del "de a uno": aunque la api se equivoque, Ollama no genera dos a la vez para el mismo modelo.')]),
      ('  api:', [('healthcheck:', 'La imagen de Java no trae <code>curl</code>: se abre el socket con <code>/dev/tcp</code> de bash y se busca <code>"UP"</code>.')]),
      ('  gateway:', [('LAB_KEYS', '<code>${VAR:-}</code> deja la variable vacía si falta: el compose se puede validar sin <code>.env</code>, y es el gateway quien se niega a arrancar sin claves.'),
                      ('ports:', 'Sin <code>127.0.0.1</code>, cualquiera en tu red llegaría al puerto.')]),
      ('  prometheus:', [])])
entero('bash', '.env.example', rd('.env.example'), 'Plantilla de las diez claves.', 'Compose, después de copiarlo como .env.', 'Nada.', 'LAB_KEYS.', 'gateway')
entero('bash', '.gitignore', rd('.gitignore'), 'Deja fuera las claves y lo compilado.', 'Git.', 'Nada.', 'Nada.', 'gateway')
entero('text', 'api/Dockerfile', rd('api/Dockerfile'), 'Empaqueta el jar de la api.', '<code>docker compose build</code>.', 'El jar compilado.', 'Una imagen que corre como usuario sin privilegios.', 'api worker')
entero('text', 'gateway/Dockerfile', rd('gateway/Dockerfile'), 'Empaqueta el jar del gateway.', '<code>docker compose build</code>.', 'El jar compilado.', 'La imagen del gateway.', 'gateway')
entero('yaml', 'prometheus/prometheus.yml', rd('prometheus/prometheus.yml'), 'Dice qué recoger cada 5 segundos.', 'Prometheus.', 'Las dos direcciones internas.', 'Series de tiempo.', 'prometheus')
