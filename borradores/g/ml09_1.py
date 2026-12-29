# ML09, parte 1: objetivos, la excusa con la arquitectura, el viaje corto y Antes de empezar.

add(objectives([
    'Servir un feed con seis etapas (features, candidatos de tres fuentes, filtros, ranker, re-ranking y respuesta) donde cada una tiene su límite de tiempo y el total es de 200&#8239;ms.',
    'Publicar eventos en Redpanda y aplicarlos a las features de Redis una sola vez, aunque el mensaje llegue dos veces.',
    'Entrenar un ranker LightGBM repasando el pasado en orden, con la misma función de features que usa el servicio.',
    'Responder algo útil cuando Redis no está, cuando el ranker tarda y cuando todos piden la misma clave.',
    'Ver cada request como un trace en Jaeger, medir el p99 con k6 y sacar un modelo nuevo a una parte de los usuarios.',
]))

# ---------------------------------------------------------------- la excusa
add('<h2 id="excusa">La excusa</h2>\n')
add(f'<p>ML01 contaba lo popular, ML02 buscaba vecinos, ML04 guardaba vectores. Cada una respondía una pregunta a la vez, sin reloj y sin fallas. Un feed real hace todo junto en cada apertura de la aplicación, y la persona espera. <a href="{M50}#request">M50</a> reparte ese tiempo entre etapas; esta guía escribe el reparto en código y comprueba qué pasa cuando una etapa no llega.</p>\n')
add(f'<p>El sistema es un feed de películas sobre MovieLens small. Una request trae el estado de la persona desde Redis, junta candidatos de tres fuentes (lo popular, lo parecido a lo que le gustó y los vecinos de su vector), saca lo ya visto y lo retirado, los ordena con un modelo y arma una página variada. Mientras tanto, lo que la gente hace entra por Redpanda y actualiza Redis. La forma es la de Clip en <a href="{M52}#arquitectura">M52</a>, en chico y en una sola máquina. {REF}</p>\n')


def arch():
    f = 'fml091'
    b = ['<rect class="dg-frame" x="8" y="32" width="754" height="478" rx="8"/>', text(20, 502, 'tu máquina', 'dg-group')]
    b.append('<rect class="dg-frame" x="196" y="44" width="220" height="362" rx="8"/>')
    b.append(text(208, 396, 'proceso: feed servir', 'dg-group'))
    for i, (part, lab, sub) in enumerate([('features', 'features', '20 ms'), ('candidatos', 'candidatos', '40 ms'), ('filtros', 'filtros', '15 ms'),
                                          ('ranker', 'ranker', '80 ms'), ('reranking', 're-ranking', '15 ms')]):
        y = 56 + i * 48
        b.append(f'<g data-part="{part}"><rect class="dg-layer" x="208" y="{y}" width="196" height="38" rx="6" style="--c: var(--l-{"gpu" if part == "ranker" else "service"})"/>'
                 + text(218, y + 24, f'{i + 1}. {lab}', 'dg-small') + text(394, y + 24, sub, 'dg-tiny', 'end') + '</g>')
    b.append(box(208, 326, 196, 46, 'api.py', '127.0.0.1:8000', 'service', 'api'))
    b.append(box(20, 326, 140, 46, 'curl, k6, fallas', 'HTTP', 'client', 'clientes'))
    b.append(box(20, 440, 140, 46, 'tu terminal', 'uv run feed', 'client', 'terminal'))
    b.append(box(208, 440, 196, 46, 'offline', 'preparar, entrenar', 'service', 'offline'))
    b.append(box(574, 56, 172, 46, 'Jaeger', ':54318 y :56686', 'external', 'jaeger'))
    b.append(box(574, 150, 172, 60, 'Redis', ':56379', 'cache', 'redis'))
    b.append(box(574, 248, 172, 46, 'consumidor', 'feed consumir', 'service', 'consumidor'))
    b.append(box(574, 326, 172, 46, 'Redpanda', ':19092', 'queue', 'redpanda'))
    b.append(box(574, 440, 172, 46, 'datos/', 'modelos, vecinos', 'db', 'artefactos'))
    b.append(edge(f, 'M160 349 H206'))
    b.append(edge(f, 'M404 349 H572'))
    b.append(edge(f, 'M660 326 V296'))
    b.append(edge(f, 'M660 248 V212'))
    b.append(edge(f, 'M404 170 H572'))
    b.append(edge(f, 'M306 56 V20 H660 V54', dashed=True))
    b.append(edge(f, 'M160 463 H206'))
    b.append(edge(f, 'M404 463 H572'))
    b.append(edge(f, 'M572 449 H440 V362 H406', dashed=True))
    for n, x, y in [(1, 180, 349), (2, 490, 349), (3, 660, 311), (4, 660, 230), (5, 490, 170), (6, 490, 20), (7, 180, 463), (8, 490, 463), (9, 440, 410)]:
        b.append(pin(n, x, y))
    desc = ('Todo corre en tu máquina. A la izquierda, curl, k6 y fallas.py piden a la API; debajo, tu terminal corre los comandos. En el centro, '
            'el proceso feed servir, con api.py y cinco etapas en orden: features 20 ms, candidatos 40, filtros 15, ranker 80 y re-ranking 15. '
            'A la derecha, Jaeger, Redis, el consumidor y Redpanda. Abajo, el proceso offline y la carpeta datos. Nueve flechas numeradas.')
    return svg(f, 770, 516, 'El feed: qué corre dónde y qué viaja por cada flecha', desc, '\n'.join(b))


add(figure(arch(), '<b>Figura ML09.1.</b> Todo lo que vas a armar. Redis, Redpanda y Jaeger corren en Docker; la API, el consumidor y el entrenamiento son procesos de Python. Los milisegundos son el límite de cada etapa; con los 30 de margen suman 200.', arch=True))
add('<p>Cada flecha numerada es una conversación entre dos piezas:</p>\n')
add(table(['#', 'De → a', 'Protocolo y formato', 'Ejemplo', 'Con qué permiso'], [
    ['1', 'curl, k6 → <code>api.py</code>', 'HTTP/1.1, JSON', '<code>GET /v1/feed?user_id=1&amp;k=10</code>', 'ninguno, y por eso escucha solo en <code>127.0.0.1</code>'],
    ['2', '<code>api.py</code> → Redpanda', 'protocolo de Kafka al 19092; el valor es JSON', 'clave <code>1</code>, valor con <code>event_id</code>', 'sin autenticación, solo local'],
    ['3', 'Redpanda → consumidor', 'protocolo de Kafka; el consumidor pide', 'un mensaje del tópico <code>eventos</code>', 'el grupo <code>features</code>'],
    ['4', 'consumidor → Redis', 'RESP, una transacción', '<code>HSET u:1</code>, <code>ZINCRBY popular</code>', 'sin contraseña, solo local'],
    ['5', 'etapas → Redis', 'RESP, lecturas en pipeline', '<code>HGETALL u:1</code>, <code>ZREVRANGE popular</code>', 'sin contraseña, solo local'],
    ['6', '<code>api.py</code> → Jaeger', 'OTLP sobre HTTP, al 54318', 'un lote de spans', 'sin autenticación, solo local'],
    ['7', 'terminal → offline', 'un proceso nuevo por comando', '<code>uv run feed entrenar</code>', 'tu usuario'],
    ['8', 'offline → <code>datos/</code>', 'archivos JSON, npz y texto de LightGBM', '<code>ranker-v1.txt</code>, <code>vecinos.json</code>', 'tu usuario'],
    ['9', '<code>datos/</code> → <code>api.py</code>', 'lectura al arrancar', 'modelo, vectores, títulos y lista de respaldo', 'solo lectura'],
]))
add('<p>La frontera es tu máquina: los cinco puertos (8000, 19092, 56379, 54318 y 56686) escuchan en <code>127.0.0.1</code> y ninguno pide credenciales. Lo único que sale a Internet es la descarga de MovieLens y de las imágenes y paquetes. El comando <code>feed cargar</code>, además, escribe en Redis el estado inicial.</p>\n')

add('<h3 id="excusa-viaje">El viaje, por adelantado</h3>\n')
add('<p>Una request y un evento. La versión con cada salto está en <a href="#viaje">El viaje de un dato</a>.</p>\n')
add(figure(flow('fml09v', 'Una request del feed en seis pasos y el evento que la cambia',
                'Seis cajas: features, candidatos, filtros, ranker, re-ranking y respuesta. Después, el evento de la persona pasa por Redpanda y el consumidor hasta Redis, y la siguiente request ya lo ve.',
                [('Features', 'quién es, qué vio'), ('Candidatos', 'tres fuentes a la vez'), ('Filtros', 'visto y retirado'), ('Ranker', 'ordena con LightGBM'),
                 ('Re-ranking', 'variedad'), ('Respuesta', '10 películas'), ('Evento', 'POST, Redpanda'), ('Consumidor', 'actualiza Redis')]),
              '<b>Figura ML09.2.</b> La fila de arriba es la request; la de abajo, lo que la persona hace después.'))

# ---------------------------------------------------------------- antes de empezar
add('<h2 id="antes">Antes de empezar</h2>\n')
add('<h3 id="ae-repaso">Lo que viene de las guías anteriores</h3>\n')
add('<p>Esta guía funciona sola: trae todos sus archivos, más chicos que los de las guías donde cada idea se explica a fondo.</p>\n')
add(figure(cards('fml09r', 'Lo que vuelve de ML00, ML01, ML02 y ML04', 'Cuatro tarjetas: partir por tiempo, lo popular, ítem a ítem y los vectores, con lo que se vio y cómo vuelve aquí.', [
    ('Partir por tiempo', 'El pasado entrena y el futuro examina (ML00).', 'Tres tramos: artefactos, ranker y tráfico.'),
    ('Lo popular', 'Contar positivos por película (ML01).', 'Fuente de candidatos, respaldo y vara de comparación.'),
    ('Ítem a ítem', 'Coseno entre columnas de la matriz (ML02).', 'La segunda fuente, precalculada en Redis.'),
    ('Vectores', 'Vecinos en un espacio aprendido (ML04).', 'La tercera fuente, con SVD y búsqueda exacta.'),
]), '<b>Figura ML09.3.</b> Lo que vuelve.'))
add(table(['Idea', 'Dónde se explica a fondo', 'Dónde la usas aquí'], [
    ['La partición por tiempo', f'<a href="{ML0}#ae-particion">ML00</a>', '<a href="#paso-datos">Paso 1</a>'],
    ['Lo popular como línea base', f'<a href="{ML1}#ae-popular">ML01</a>', '<a href="#paso-ranker">Paso 5</a>'],
    ['El filtrado ítem a ítem', f'<a href="{ML2}">ML02</a>', '<a href="#paso-offline">Paso 2</a>'],
    ['La búsqueda de vecinos', f'<a href="{ML4}#ae-ann">ML04</a>', '<a href="#paso-candidatos">Paso 4</a>'],
    ['El ranking', f'<a href="{M46}">M46</a>', '<a href="#paso-ranker">Paso 5</a>'],
    ['El re-ranking', f'<a href="{M47}">M47</a>', '<a href="#paso-candidatos">Paso 4</a>'],
]))

add('<h3 id="ae-instalar">Qué tienes que tener instalado</h3>\n')
add(table(['Herramienta', 'Para qué', 'Cómo comprobarlo'], [
    ['Git Bash, solo en Windows', 'Los comandos son de bash.', '<code>bash --version</code>'],
    ['uv', 'Instala Python 3.13 y las dependencias.', '<code>uv --version</code>'],
    ['Docker con Compose', 'Redpanda, Redis y Jaeger.', '<code>docker compose version</code>'],
    ['curl', 'Pedir el feed a mano.', '<code>curl --version</code>'],
    ['k6', 'La carga. Se instala aparte: <code>winget install k6 --source winget</code> o <code>brew install k6</code>.', '<code>k6 version</code>'],
]))
add(f'<p>Cómo se instalan la terminal y uv está en <a href="{ML0}#ae-terminal">ML00</a>; Docker, en <a href="{ML1}#ae-docker">ML01</a>; la instalación de k6 la describe su documentación {DOC}. Crea la carpeta y entra:</p>\n')
add(code('bash', 'mkdir ml09-feed\ncd ml09-feed\nmkdir feed tests'))

add('<h3 id="ae-lamina">Los términos de la guía</h3>\n')
add(figure(plate('fml09l', 'Lámina ML09.A: los términos del feed', 'Doce términos en una rejilla: presupuesto, plazo, degradación, feature store, evento, grupo de consumo, idempotencia, corte, cupo, clave caliente, canary y trace.',
                 [('Presupuesto', 'ms por etapa'), ('Plazo', 'lo que queda'), ('Degradación', 'peor pero a tiempo'),
                  ('Feature store', 'u:1, i:318'), ('Evento', 'event_id'), ('Grupo de consumo', 'features'),
                  ('Idempotencia', 'dos veces, un efecto'), ('Corte', '5 fallos, 5 s'), ('Cupo', '4 hilos'),
                  ('Clave caliente', 'popular'), ('Canary', 'v2 al 10 %'), ('Trace', 'spans por etapa')]),
              '<b>Lámina ML09.A.</b> Los doce términos, con su ejemplo en esta guía.'))
add(plate_key([
    ('Presupuesto de latencia', 'Cuántos milisegundos puede gastar cada etapa para que el total se cumpla.', 'ae-presupuesto', 'El presupuesto'),
    ('Plazo', 'El reloj de una request concreta: cuánto lleva y cuánto le queda.', 'ae-presupuesto', 'El presupuesto'),
    ('Degradación', 'Responder algo más pobre pero a tiempo cuando una pieza falla.', 'ae-degradar', 'Degradar'),
    ('Feature store', 'La base rápida con lo que el modelo necesita saber de cada persona y cada película.', 'ae-features', 'Features en línea'),
    ('Evento', 'Un hecho que ya pasó, con un id propio: la persona 1 puso 5 a la película 318.', 'ae-eventos', 'El log de eventos'),
    ('Grupo de consumo', 'El nombre con el que un consumidor recuerda hasta dónde leyó.', 'ae-eventos', 'El log de eventos'),
    ('Idempotencia', 'Aplicar el mismo evento dos veces deja lo mismo que aplicarlo una.', 'ae-eventos', 'El log de eventos'),
    ('Corte', 'Dejar de llamar por unos segundos a algo que viene fallando (circuit breaker).', 'ae-degradar', 'Degradar'),
    ('Cupo', 'Cuántos cálculos del ranker pueden correr a la vez.', 'ae-degradar', 'Degradar'),
    ('Clave caliente', 'Una clave que casi todas las requests leen.', 'ae-caliente', 'La clave caliente'),
    ('Canary', 'Dar el modelo nuevo a una parte pequeña y comparar antes de dárselo a todos.', 'ae-canary', 'Canary'),
    ('Trace', 'El registro de una request, partido en un span por etapa.', 'ae-traces', 'Traces'),
]))

# ---------- presupuesto
add('<h3 id="ae-presupuesto">El presupuesto de 200 ms</h3>\n')
add(analogy('Un examen de 200 minutos con seis preguntas. Si no te asignas un tiempo por pregunta, la primera que se complica se come las demás. Y si una no sale a tiempo, escribes lo que tengas y sigues: entregar en blanco es peor.'))
add(f'<p>El <dfn data-term="presupuesto-latencia">presupuesto de latencia</dfn> reparte el total antes de escribir el código; la cuenta está en <a href="{M50}#presupuesto">M50</a>. Aquí es una tabla en <code>config.py</code> y una prueba que comprueba que suma 200. Cada etapa recibe el menor de dos números: su límite y lo que le queda a la request menos el margen. Los límites son una decisión de diseño {REF}, no una medición: tú mides en tu máquina cuánto usa cada etapa y los ajustas.</p>\n')


def presupuesto_fig():
    f = 'fml09p'
    b = [text(20, 24, '200 ms en total', 'dg-group')]
    x = 20
    for lab, ms, layer in [('features', 20, 'cache'), ('candidatos', 40, 'service'), ('filtros', 15, 'service'), ('ranker', 80, 'gpu'), ('re-rank', 15, 'service'), ('margen', 30, None)]:
        w = ms * 3.65
        cls = f'class="dg-layer" style="--c: var(--l-{layer})"' if layer else 'class="dg-box" stroke-dasharray="6 4"'
        b.append(f'<rect {cls} x="{x:g}" y="38" width="{w:g}" height="50" rx="4"/>')
        b.append(text(x + w / 2, 60, lab, 'dg-tiny', 'middle'))
        b.append(text(x + w / 2, 78, f'{ms} ms', 'dg-tiny', 'middle'))
        x += w
    b.append(text(20, 116, 'Si features gasta 18 y candidatos 39, al ranker le quedan min(80, 170 − gastado).', 'dg-small'))
    b.append(text(20, 138, '170 = 200 − 30 de margen para armar la respuesta y enviarla.', 'dg-tiny'))
    return svg(f, 770, 152, 'El presupuesto de latencia', 'Una barra de 200 milisegundos partida en features 20, candidatos 40, filtros 15, ranker 80, re-ranking 15 y margen 30.', '\n'.join(b))


add(figure(presupuesto_fig(), '<b>Figura ML09.4.</b> El reparto. El ranker se lleva la mayor parte porque es el único que hace cálculo pesado.'))
add(figure(ficha('fml09f1', 'el plazo', 'El nombre de la etapa y la corrutina que hay que correr.', 'Calcula el límite, corre la etapa con ese tope y anota si no llegó.',
                 'El resultado, o None y una fila en degradadas.', ['límite = min(80, 170 − 60) = 80 ms', '→ timeout: {"etapa": "ranker", "motivo": "timeout"}'],
                 'Una etapa colgada retiene la request hasta que el cliente se rinde.', '<code>feed/etapas.py</code>, paso 8'),
              '<b>Figura ML09.5.</b> La ficha del plazo.'))

# ---------- eventos
add('<h3 id="ae-eventos">El log de eventos</h3>\n')
add(analogy('El cuaderno de una portería. Cada visita se anota en orden, nadie borra líneas, y cada quien que lo lee deja un marcador donde quedó. Si alguien se distrae y relee una línea, no hace pasar dos veces a la visita: mira primero si ya la atendió.'))
add(f'<p>Redpanda guarda los eventos en un <b>tópico</b> partido en particiones, y habla el protocolo de Kafka {DOC}; la teoría está en <a href="../modules/m07-mensajeria.html">M07</a>. La clave del mensaje es la persona, así que sus eventos caen en la misma partición y llegan en orden. El consumidor confirma el offset <b>después</b> de aplicar: si se muere en medio, al volver repite. Eso es entrega <i>al menos una vez</i>, y obliga a que aplicar sea <dfn data-term="idempotencia">idempotente</dfn>: cada evento trae un <code>event_id</code>, y la marca y los efectos se escriben en la misma transacción de Redis.</p>\n')
add(figure(flow('fml09e', 'Un evento que llega dos veces', 'El consumidor aplica el evento y se muere antes de confirmar el offset. Al volver lo recibe de nuevo, encuentra la marca evt:x en Redis, no suma nada y confirma.',
                [('Recibe', 'offset 41, id x'), ('Transacción', 'marca x y suma 1'), ('Se muere', 'sin confirmar'), ('Vuelve', 'offset 41 otra vez'), ('Ve la marca', 'no suma'), ('Confirma', 'offset 42')], 'queue'),
              '<b>Figura ML09.6.</b> Por qué la marca va en la misma transacción que la suma: si fueran dos pasos, morirse entre ellos perdería o duplicaría el evento.'))

# ---------- features
add('<h3 id="ae-features">Features en línea y la misma cuenta en los dos lados</h3>\n')
add(analogy('Una receta que la cocina de pruebas escribe en gramos y la del restaurante lee en tazas. El plato sale distinto y nadie ve un error. La solución es que las dos usen la misma hoja.'))
add(f'<p>El <dfn data-term="feature-store">feature store</dfn> online es Redis: por persona, cuántas veces calificó, sus últimas positivas, sus géneros y lo que ya vio; por película, cuántas la vieron y cuántas les gustó. El entrenamiento necesita los mismos números <b>como estaban entonces</b>. Si se calculan con otro código, el modelo aprende una cosa y sirve otra: <dfn data-term="distorsion-entrenamiento-servicio">distorsión entre entrenamiento y servicio</dfn>. Aquí las dos partes llaman a <code>features.aplicar</code> y <code>features.fila</code>. Ver <a href="{M50}#features-online">M50, features en tiempo real</a> y <a href="{M43}">M43</a>.</p>\n')
add(figure(compare('fml09s', 'Dos definiciones contra una sola', 'Con dos definiciones, el entrenamiento cuenta positivos desde 4 estrellas y el servicio desde 3, y el modelo recibe números de otra escala. Con una sola, las dos rutas llaman a la misma función.',
                   ['entrenamiento (pandas):', '  positivo si rating ≥ 4', 'servicio (otro código):', '  positivo si rating > 3', '', 'un 3.5 cuenta solo en el servicio', 'no hay error, solo peor orden'],
                   ['features.aplicar(...)', '  la llama el repaso', '  la llama el consumidor', 'features.fila(...)', '  la llama el entrenamiento', '  la llama la request', 'un cambio llega a los dos'],
                   'Dos definiciones', 'Una definición'), '<b>Figura ML09.7.</b> La distorsión no falla: devuelve listas peores.'))

# ---------- degradar
add('<h3 id="ae-degradar">Degradar en lugar de fallar</h3>\n')
add(analogy('Un restaurante que se queda sin el horno. No cierra: ofrece la carta fría, y avisa. Y si el proveedor no contesta el teléfono cinco veces, deja de llamar por un rato en lugar de tener a un mozo colgado del aparato.'))
add(f'<p><dfn data-term="graceful-degradation">Degradar</dfn> es tener decidido, etapa por etapa, qué se responde sin ella (<a href="{M50}#degradar">M50</a>). Dos piezas evitan que una dependencia enferma arrastre al resto. El <dfn data-term="circuit-breaker">corte</dfn> cuenta fallos seguidos de Redis y, al quinto, no intenta durante 5 segundos. El cupo limita a 4 los cálculos del ranker a la vez: un timeout deja de esperar al hilo, pero el hilo sigue trabajando, y sin tope las requests siguientes se apilarían detrás.</p>\n')


def degradar_fig():
    rows = [('Falta', 'Qué se hace', 'Qué pierde la persona'), ('features', 'usuario vacío', 'la personalización; puede ver repetidos'),
            ('una fuente', 'siguen las otras dos', 'variedad de candidatos'), ('filtros', 'la última lista de retiradas', 'lo retirado hace segundos'),
            ('ranker', 'orden por popularidad', 'el orden personalizado'), ('re-ranking', 'el orden del ranker', 'variedad de géneros'),
            ('todo Redis', 'lista guardada al arrancar', 'casi todo, menos la respuesta')]
    b = []
    for i, r in enumerate(rows):
        y = 12 + i * 36
        for x, w, t in [(20, 150, r[0]), (180, 250, r[1]), (440, 310, r[2])]:
            b.append(f'<rect class="{"dg-box--em" if i == 0 else "dg-box"}" x="{x}" y="{y}" width="{w}" height="30" rx="6"/>')
            b.append(text(x + 10, y + 20, t, 'dg-small'))
    return svg('fml09d', 770, 270, 'Qué se responde cuando falta cada pieza', 'Tabla de seis piezas: features, una fuente, filtros, ranker, re-ranking y todo Redis, con lo que se hace y lo que pierde la persona en cada caso.', '\n'.join(b))


add(figure(degradar_fig(), '<b>Figura ML09.8.</b> La tabla de degradación. La respuesta dice en <code>fuente</code> y <code>degradadas</code> cuál de estos casos fue.'))
add(figure(ficha('fml09f2', 'el corte', 'El resultado de cada llamada a Redis: bien o mal.', 'Cuenta fallos seguidos; al quinto se abre 5 segundos.', 'Abierto o cerrado.',
                 ['mal, mal, mal, mal, mal → abierto 5 s', 'pasan 5 s → se prueba de nuevo'], 'Con Redis colgado, cada request espera cada timeout entero.', '<code>feed/etapas.py</code>, paso 8'),
              '<b>Figura ML09.9.</b> La ficha del corte.'))

# ---------- clave caliente
add('<h3 id="ae-caliente">La clave caliente</h3>\n')
add(analogy('La oficina con una sola ventanilla por la que todos preguntan lo mismo. Pegar la respuesta en la puerta por un minuto vacía la fila, al precio de que la respuesta pueda tener un minuto de vieja.'))
add(f'<p>Cada request lee <code>popular</code>, y si una película se vuelve viral, casi todas leen su <code>i:318</code>. Es una <dfn data-term="hot-key">clave caliente</dfn>: agregar nodos no la reparte (<a href="{M50}#viral">M50</a>). La API guarda esas dos lecturas en su propio proceso durante 1&#8239;s. Con 50 requests por segundo y una réplica, <code>popular</code> se lee de Redis como mucho una vez por segundo en lugar de 50.</p>\n')
add(figure(compare('fml09k', 'La misma clave, con y sin caché en el proceso', 'Sin caché, 50 requests por segundo hacen 50 lecturas de popular en Redis. Con 1 segundo de caché en el proceso, alrededor de 1, y el dato puede tener hasta 1 segundo de viejo.',
                   ['50 requests/s', '→ 50 ZREVRANGE popular/s', '', 'dato al día', 'carga proporcional al tráfico'],
                   ['50 requests/s', '→ cerca de 1 ZREVRANGE/s', '', 'dato de hasta 1 s', 'carga proporcional a las réplicas'], 'Sin caché local', 'Con 1 s'),
              '<b>Figura ML09.10.</b> La cuenta es por réplica. Al vencer, las requests que llegan juntas pueden leer a la vez: es una estampida chica que esta guía no resuelve (<a href="../modules/m04-cache.html">M04</a>).'))

# ---------- canary
add('<h3 id="ae-canary">Canary de un modelo</h3>\n')
add(analogy('Probar la receta nueva en una de cada diez mesas, siempre las mismas, antes de cambiar la carta.'))
add(f'<p>Un <dfn data-term="canary">canary</dfn> sirve el modelo nuevo a un porcentaje de la gente (<a href="{M50}#registro">M50</a>). El grupo sale de un hash del id: la misma persona ve siempre el mismo modelo, y subir de 10 a 50 agrega gente sin mover a nadie.</p>\n')


def canary_fig():
    b = [text(20, 24, 'sha256("ranker:" + id), módulo 100', 'dg-group')]
    b.append('<rect class="dg-layer" style="--c: var(--l-gpu)" x="20" y="38" width="73" height="44" rx="6"/>')
    b.append('<rect class="dg-layer" style="--c: var(--l-service)" x="99" y="38" width="651" height="44" rx="6"/>')
    b.append(text(56, 65, 'v2', 'dg-label', 'middle'))
    b.append(text(424, 65, 'v1', 'dg-label', 'middle'))
    b.append(text(20, 108, 'grupos 0 a 9: FEED_CANARY=10', 'dg-small'))
    b.append(text(750, 108, 'grupos 10 a 99', 'dg-small', 'end'))
    b.append(text(20, 134, 'Subir a 50 pasa a v2 los grupos 10 a 49; los 0 a 9 ya estaban.', 'dg-tiny'))
    return svg('fml09c', 770, 148, 'El reparto del canary', 'Una barra de 100 grupos: del 0 al 9 reciben v2 y del 10 al 99 reciben v1.', '\n'.join(b))


add(figure(canary_fig(), '<b>Figura ML09.11.</b> El reparto es estable porque sale del id y no de un sorteo.'))

# ---------- traces
add('<h3 id="ae-traces">Traces</h3>\n')
add(analogy('La guía de envío de un paquete: cada estación sella la hora de entrada y de salida. Cuando llega tarde, no discutes: miras qué estación lo tuvo.'))
add(f'<p><dfn data-term="opentelemetry">OpenTelemetry</dfn> crea un <dfn data-term="span">span</dfn> por etapa, con su límite y, si se degradó, el motivo; todos juntos son un <dfn data-term="trace">trace</dfn> (<a href="../modules/m11-observabilidad.html">M11</a>). Salen en lotes, desde otro hilo, hacia Jaeger: si Jaeger no está, la request no lo nota.</p>\n')


def trace_fig():
    b = [text(20, 24, 'un trace (las barras muestran el límite de cada etapa, no una medición)', 'dg-small')]
    b.append('<rect class="dg-box--em" x="170" y="36" width="580" height="24" rx="4"/>')
    b.append(text(160, 53, 'feed', 'dg-small', 'end'))
    for i, (lab, ini, ms) in enumerate([('features', 0, 20), ('candidatos.*', 20, 40), ('filtros', 60, 15), ('ranker', 75, 80), ('reranking', 155, 15)]):
        y = 68 + i * 30
        b.append(text(160, y + 17, lab, 'dg-small', 'end'))
        b.append(f'<rect class="dg-layer" style="--c: var(--l-{"gpu" if lab == "ranker" else "service"})" x="{170 + ini * 2.9:g}" y="{y}" width="{ms * 2.9:g}" height="24" rx="4"/>')
    return svg('fml09t', 770, 222, 'Un trace del feed', 'Un span raíz llamado feed y, debajo y en escalera, features, las tres fuentes de candidatos, filtros, ranker y re-ranking.', '\n'.join(b))


add(figure(trace_fig(), '<b>Figura ML09.12.</b> Cómo se lee en Jaeger. Las tres fuentes salen como tres spans que empiezan juntos.'))
