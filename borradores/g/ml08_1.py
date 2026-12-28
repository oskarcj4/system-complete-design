# ML08, parte 1: objetivos, excusa, antes de empezar, endpoints, dependencias, infraestructura.

add(objectives([
    'Calcular cuántos usuarios por grupo necesita un experimento, con la regla 16 σ² / δ² y sin redondear, y comprobar la potencia que queda.',
    'Repartir usuarios con un hash estable, revisar el SRM antes que nada y analizar con la misma unidad que sorteaste.',
    'Simular un A/B con efecto novedad y reducir su varianza con CUPED.',
    'Estimar con IPS y SNIPS cómo le iría a una política que no mostraste, sobre Open Bandit Dataset y su propensión registrada.',
    'Provocar cuatro maneras de declarar ganador a algo que no lo es.',
]))

# ---------------------------------------------------------------- excusa
add('<h2 id="excusa">La excusa</h2>\n')
add(f'<p>El ranker nuevo de Mercado Barrio gana offline. ¿Lo lanzas? <a href="{M49}#offline">M49</a> explica por qué eso solo sirve para descartar: decide un <dfn data-term="ab-testing">experimento A/B</dfn>. Y antes de gastar semanas de tráfico hay dos preguntas: cuántos usuarios hacen falta, y si los registros de la política actual ya dicen algo de la nueva.</p>\n')
add(f'<p>Esta guía arma las dos respuestas en chico: una calculadora de potencia, una tienda simulada donde tú pones el efecto real y por eso sabes si el análisis acierta, un servicio que asigna variantes, y un estimador <b>IPS</b> probado contra Open Bandit Dataset, donde hay registros de dos políticas y se puede comparar la estimación con lo medido. La línea base de la serie, lo más popular de <a href="{ML1}">ML01</a>, vuelve como una de las políticas que se evalúan sin lanzarlas.</p>\n')


def arch():
    f = 'fml081'
    b = ['<rect class="dg-frame" x="8" y="8" width="754" height="414" rx="8"/>', text(20, 412, 'tu máquina', 'dg-group')]
    b.append(box(24, 40, 140, 46, 'tu terminal', 'uv run exp …', 'client', 'terminal'))
    b.append(box(24, 130, 140, 46, 'curl', 'HTTP :8000', 'client', 'curl'))
    b.append(box(24, 220, 140, 46, 'fallas.py', 'cuatro fallas', 'external', 'fallas'))
    b.append(box(24, 310, 140, 46, 'tests/', 'pytest', 'service', 'tests'))
    b.append('<rect class="dg-frame" x="200" y="28" width="370" height="340" rx="8"/>')
    b.append(text(212, 46, 'el paquete exp', 'dg-group'))
    items = [('potencia', 'potencia.py', 212, 62), ('asignacion', 'asignacion.py', 392, 62),
             ('estadistica', 'estadistica.py', 212, 120), ('simulador', 'simulador.py', 392, 120),
             ('cuped', 'cuped.py', 212, 178), ('mirar', 'mirar.py', 392, 178),
             ('ips', 'ips.py', 212, 236), ('politicas', 'obd, politicas', 392, 236),
             ('evaluar', 'evaluar.py, cli.py', 212, 294), ('api', 'api.py, almacen.py', 392, 294)]
    for part, lab, x, y in items:
        b.append(box(x, y, 166, 40, lab, None, 'service', part))
    b.append(box(608, 60, 140, 46, 'obd/', 'CSV de zr-obp', 'db', 'obd'))
    b.append(box(608, 291, 140, 46, 'experimentos.db', 'SQLite', 'db', 'sqlite'))
    b.append(edge(f, 'M164 63 H198'))
    b.append(edge(f, 'M164 153 H186 V386 H475 V336'))
    b.append(edge(f, 'M164 243 H198'))
    b.append(edge(f, 'M164 333 H198'))
    b.append(edge(f, 'M608 83 H584 V256 H560'))
    b.append(edge(f, 'M558 314 H606'))
    for n, x, y in [(1, 181, 63), (2, 320, 386), (3, 181, 243), (4, 181, 333), (5, 584, 160), (6, 588, 314)]:
        b.append(pin(n, x, y))
    desc = ('Todo corre en tu máquina. A la izquierda tu terminal, curl, fallas.py y las pruebas. En el centro el paquete exp con potencia, asignacion, '
            'estadistica, simulador, cuped, mirar, ips, obd y politicas, evaluar y cli, api y almacen. A la derecha, la carpeta obd con los CSV y la base '
            'SQLite. Seis flechas: el comando, curl a la API, fallas.py, las pruebas, la lectura de los CSV y la escritura en SQLite.')
    return svg(f, 770, 430, 'Experimentos: qué corre dónde', desc, '\n'.join(b))


fig(1, arch(), 'Todo lo que vas a armar. No hay servidores externos ni contenedores: un paquete de Python, unos CSV y un archivo SQLite.', arch=True)
add(table(['#', 'De → a', 'Protocolo y formato', 'Ejemplo', 'Con qué permiso'], [
    ['1', 'terminal → <code>cli.py</code>', 'argumentos de línea de comandos', '<code>uv run exp potencia --p 0.05</code>', 'tu usuario'],
    ['2', 'curl → <code>api.py</code>', 'HTTP/1.1 en <code>127.0.0.1:8000</code>, JSON', '<code>GET /experimentos/x/resumen</code>', 'ninguno: por eso escucha solo en tu máquina'],
    ['3', '<code>fallas.py</code> → el paquete', '<code>import</code>', '<code>simular(Mundo(perdidos=0.03), 1)</code>', 'tu usuario'],
    ['4', '<code>tests/</code> → el paquete', '<code>import</code>', '<code>TestClient(crear_app(…))</code>', 'una base en una carpeta temporal'],
    ['5', '<code>obd/</code> → <code>obd.py</code>', 'archivos CSV', '<code>obd/bts/all/all.csv</code>', 'solo lectura'],
    ['6', '<code>almacen.py</code> → SQLite', 'SQL con parámetros', '<code>INSERT OR IGNORE INTO compras …</code>', 'tu usuario, un archivo del proyecto'],
]))
add('<p>Hacia Internet solo salen dos descargas, una vez: las dependencias con uv y el repositorio que trae los datos. No se envía nada tuyo a ninguna parte.</p>\n')
add('<h3 id="excusa-viaje">El viaje, por adelantado</h3>\n')
add('<p>Un experimento de punta a punta. La versión con cada salto está en <a href="#viaje">El viaje de un dato</a>.</p>\n')
fig(2, flow('fml08v0', 'Un experimento en ocho pasos', 'Calcular el tamaño, asignar, exponer, registrar compras, revisar SRM, ajustar con CUPED, comparar y decidir.',
            [('Potencia', 'cuántos usuarios'), ('Asignar', 'hash estable'), ('Exponer', 'una fila por usuario'), ('Registrar', 'cada compra una vez'),
             ('SRM', 'primero'), ('CUPED', 'menos ruido'), ('Comparar', 'diferencia e intervalo'), ('Decidir', 'en la fecha fijada')]),
    'El orden importa: un SRM invalida todo lo que viene después.')

# ---------------------------------------------------------------- antes
add('<h2 id="antes">Antes de empezar</h2>\n')
add('<h3 id="ae-repaso">Lo que viene de ML00 y ML01</h3>\n')
fig('R', cards('fml08r', 'Lo que vuelve', 'Tres ideas: el intervalo, la diferencia y lo popular.', [
    ('Intervalos', 'Una media sola no dice cuánto puede moverse (ML01).', 'Cada diferencia del A/B y cada SNIPS llevan el suyo.'),
    ('Diferencia pareada', 'Comparar a los mismos usuarios quita ruido (ML01).', 'CUPED busca lo mismo con la historia de cada usuario.'),
    ('Lo popular', 'La línea base de la serie (ML01).', 'Es una política que se evalúa sin lanzarla.'),
]), 'Lo que vuelve, y dónde.')
add(table(['Idea', 'Dónde se explica', 'Dónde la usas aquí'], [
    ['El intervalo', f'<a href="{ML1}#ae-bootstrap">ML01, El bootstrap</a>', '<a href="#paso-ips">Paso 7</a>'],
    ['La diferencia pareada', f'<a href="{ML1}#ae-pareada">ML01</a>', '<a href="#paso-cuped">Paso 5</a>'],
    ['Lo popular', f'<a href="{ML1}#ae-popular">ML01</a>', '<a href="#paso-obd">Paso 8</a>'],
]))
add('<h3 id="ae-instalar">Qué tienes que tener instalado</h3>\n')
add(table(['Herramienta', 'Para qué', 'Cómo comprobarlo'], [
    ['Git Bash, solo en Windows', 'Los comandos son de bash.', '<code>bash --version</code>'],
    ['git', 'Traer los datos en el paso 8 y subir tu repositorio.', '<code>git --version</code>'],
    ['uv', 'Instala Python 3.13 y las dependencias.', '<code>uv --version</code>'],
    ['curl', 'Hablar con la API.', '<code>curl --version</code>'],
]))
add(f'<p>La terminal y uv se instalan como en <a href="{ML0}#ae-terminal">ML00</a>. La guía funciona sola: no usa MovieLens ni el código de las anteriores.</p>\n')

add('<h3 id="ae-lamina">Los términos de la guía</h3>\n')
fig('A', plate('fml08l', 'Lámina ML08.A: los términos', 'Nueve términos en una rejilla.', [
    ('Potencia', 'P(ver lo que existe)'), ('δ (delta)', 'cambio mínimo'), ('Unidad', 'lo que se sortea'),
    ('SRM', 'reparto roto'), ('Novedad', 'efecto que se apaga'), ('CUPED', 'restar la historia'),
    ('Propensión', 'P con que se eligió'), ('IPS', 'pesar por 1 / p'), ('SNIPS', 'dividir por Σ pesos')], 'service'),
    'Los nueve términos. La clave dice dónde se explica cada uno.')
add(plate_key([
    ('Potencia', 'La probabilidad de detectar un efecto que existe.', 'ae-potencia', 'Potencia'),
    ('δ', 'El cambio más chico que justificaría lanzar. Lo fija el negocio.', 'ae-potencia', 'Potencia'),
    ('Unidad de aleatorización', 'Lo que se sortea: aquí, el usuario.', 'ae-unidad', 'La unidad'),
    ('SRM', 'Los grupos no tienen el tamaño que deberían.', 'ae-srm', 'SRM y novedad'),
    ('Efecto novedad', 'Lo nuevo sube al principio y después baja.', 'ae-srm', 'SRM y novedad'),
    ('CUPED', 'Restar lo que cada usuario iba a hacer igual.', 'ae-cuped', 'CUPED'),
    ('Propensión', 'La probabilidad con que la política eligió lo que mostró.', 'ae-ips', 'IPS'),
    ('IPS', 'Estimar otra política pesando cada fila por 1 / propensión.', 'ae-ips', 'IPS'),
    ('SNIPS', 'IPS dividido por la suma de los pesos.', 'ae-ips', 'IPS'),
]))

add('<h3 id="ae-potencia">Potencia y tamaño de muestra</h3>\n')
add(analogy('Buscar una moneda en un cuarto a oscuras. Una moneda grande (un cambio grande) se encuentra con una linterna chica. Para una diminuta necesitas mucha más luz, y si apagas la linterna antes de tiempo dirás que no había moneda.'))
add(f'<p>Con α = 0.05 y potencia del 80&#8239;%, hacen falta cerca de 16 σ² / δ² usuarios por grupo (<a href="{M49}#potencia">M49</a>). Para una tasa de compra p, σ² = p (1 − p). Con p = 0.05 y δ = 0.001: 16 × 0.0475 / 0.000001 = 760 000. Como δ va al cuadrado, la mitad de δ cuesta cuatro veces más.</p>\n')
fig(3, ficha('fml08f1', 'la potencia', 'La tasa base, el cambio mínimo δ, α y la potencia buscada.', 'Calcula cuántos usuarios por grupo hacen falta.',
             'Un número y, con el tráfico, una duración.', ['p = 0.05, δ = 0.001', '16 x 0.0475 / 0.001^2 = 760 000'],
             'El experimento corre sin poder ver el efecto y concluye "sin diferencia".', '<code>exp/potencia.py</code>, paso 2'),
    'La ficha de la potencia.')

add('<h3 id="ae-unidad">La unidad que se sortea</h3>\n')
add(analogy('Probar dos recetas en un comedor. Si cambias de receta en cada cucharada, nadie puede decir cuál le gustó. Se sortean comensales, y se cuenta una opinión por comensal, aunque haya repetido tres platos.'))
add(f'<p>Se sortea al usuario (<a href="{M49}#ab-rec">M49</a>), con un hash del nombre del experimento y su id. El análisis tiene que respetarlo: las visitas de una persona se parecen entre sí, así que contarlas como personas distintas hace creer que hay más información de la que hay. Si la métrica es "compras por visita", el <b>método delta</b> calcula su error usando una fila por usuario.</p>\n')
fig(4, compare('fml08u', 'Dos usuarios, ocho visitas', 'Usuario 1 compra en sus cuatro visitas, usuario 2 en ninguna. Contando visitas el error es 0.189; contando usuarios, 0.5.',
               ['8 observaciones "independientes"', 'tasa 4 / 8 = 0.5', 'error = raíz(0.25 / 7) = 0.189', 'intervalo demasiado angosto'],
               ['2 usuarios: [4 de 4] y [0 de 4]', 'tasa 4 / 8 = 0.5', 'método delta: error = 0.5', 'la incertidumbre real'],
               'Contar visitas', 'Contar usuarios'), 'La misma tasa, con errores muy distintos. Es la cuenta de <code>test_analizar_por_visita_promete_de_mas</code>.')

add('<h3 id="ae-srm">SRM y efecto novedad</h3>\n')
add(analogy('Una balanza que se revisa antes de pesar. Si marca algo con los platos vacíos, ninguna medida posterior sirve. El SRM es esa revisión.'))
add(f'<p>Un <b>SRM</b> (sample ratio mismatch) es un reparto que se aparta del esperado más de lo que explica el azar. Con 1 000 000 contra 995 000, χ² = 2 × 2 500² / 997 500 = 12.53 (<a href="{M49}#trampas">M49</a>). La causa suele ser que algo saca usuarios de un solo grupo, y lo que sacó no es una muestra al azar. La <b>novedad</b> es distinta: el reparto está bien, pero la primera semana exagera el efecto.</p>\n')
fig(5, compare('fml08s', 'Qué delata cada problema', 'El SRM se ve en el tamaño de los grupos; la novedad, en la curva día por día.',
               ['se mira: cuántos usuarios hay', 'prueba: chi cuadrado', 'umbral: p < 0.001', 'respuesta: no leer el resultado'],
               ['se mira: la diferencia día por día', 'prueba: la forma de la curva', 'primer día alto, después baja', 'respuesta: decidir con la parte estable'],
               'SRM', 'Novedad', bad_left=False), 'Dos problemas distintos, dos revisiones distintas.')

add('<h3 id="ae-cuped">CUPED</h3>\n')
add(analogy('Medir cuánto creció cada planta y no su altura final: las que ya eran altas dejan de confundir.'))
add(f'<p>Gran parte del ruido es que unas personas compran mucho y otras nada. <b>CUPED</b> resta lo que se esperaba de cada usuario por su historia: Y′ = Y − θ (X − media de X), con θ = cov(X, Y) / var(X). La varianza queda en var(Y) (1 − ρ²) (<a href="{M49}#cuped">M49</a>). La condición: X se mide antes de asignar.</p>\n')
fig(6, ficha('fml08f2', 'CUPED', 'Por usuario: lo que hizo durante el experimento (Y) y antes (X).', 'Resta a Y la parte que X ya explicaba.',
             'La misma diferencia esperada, con menos varianza.', ['x = [1,2,3,4]  y = [2,4,6,8]', 'theta = 2  ->  y\' = [5,5,5,5]'],
             'Hacen falta más usuarios para ver el mismo cambio.', '<code>exp/cuped.py</code>, paso 5'), 'La ficha de CUPED.')

add('<h3 id="ae-ips">IPS y SNIPS</h3>\n')
add(analogy('Una encuesta que llamó a muchos jóvenes y pocos mayores. Para estimar a toda la ciudad, cada respuesta de un mayor pesa más: lo que era raro en la muestra se multiplica.'))
add(f'<p>Si la política que sirvió eligió con probabilidades conocidas y las guardó (<a href="{M47}">M47</a>, <a href="{M49}#contrafactual">M49</a>), se puede estimar otra. A cada fila le toca el peso w = probabilidad nueva / propensión. <b>IPS</b> es el promedio de w × recompensa; <b>SNIPS</b> divide por la suma de los pesos, lo que baja la varianza a cambio de un sesgo chico que se achica con más datos. La <b>muestra efectiva</b>, (Σw)² / Σw², dice a cuántas filas parejas equivale lo que tienes.</p>\n')
fig(7, ficha('fml08f3', 'el estimador IPS', 'Por fila: qué se mostró, si hubo clic y con qué probabilidad se eligió.', 'Pesa cada fila por lo que haría la política nueva dividido por la propensión.',
             'El CTR estimado de una política que no se lanzó.', ['pesos [2, 0, 4, 0], clics [1, 0, 0, 1]', 'IPS = 2/4 = 0.5   SNIPS = 2/6 = 0.33'],
             'Solo queda lanzar para saber, o comparar registros que no son comparables.', '<code>exp/ips.py</code>, paso 7'), 'La ficha de IPS.')

# ---------------------------------------------------------------- endpoints
add('<h2 id="endpoints">Los endpoints</h2>\n')
add('<p>Comandos para calcular y analizar, y una API chica para asignar y registrar.</p>\n')
add(table(['Comando', 'Qué hace'], [
    ['<code>uv run exp potencia --p 0.05 --delta 0.001</code>', 'Usuarios por grupo y la potencia que queda.'],
    ['<code>uv run exp ab --novedad 0.01</code>', 'Un A/B simulado: SRM, diferencia simple, CUPED y la curva por día.'],
    ['<code>uv run exp obd zr-obp/obd</code>', 'IPS y SNIPS de dos políticas, contra lo medido.'],
]))


def endpoint(metodo, ruta, desc, req, res, codigos):
    r = f'<p class="ep-sec">Request</p>\n{code("json", req)}' if req else ''
    li = ''.join(f'<li><span class="st st--{c[0]}xx">{c}</span><span>{t}</span></li>' for c, t in codigos)
    add(f'<div class="endpoint">\n<div class="ep-head"><span class="ep-method" data-m="{metodo}">{metodo}</span><code class="ep-path">{ruta}</code></div>\n'
        f'<p class="ep-desc">{desc}</p>\n<div class="ep-body">\n{r}<p class="ep-sec">Respuesta</p>\n{code("json", res)}<p class="ep-sec">Códigos de respuesta</p>\n<ul class="ep-responses">{li}</ul>\n</div>\n</div>\n')


endpoint('GET', '/experimentos/{experimento}/asignacion/{usuario}', 'Dice qué variante toca y registra la exposición. Pedirlo dos veces da lo mismo y deja una sola fila.',
         None, '{"usuario": "ana", "variante": "control"}', [('200', 'variante, o null si queda fuera del tráfico')])
endpoint('POST', '/experimentos/{experimento}/compras', 'Registra una compra con un id de evento que la hace idempotente.',
         '{"evento_id": "c-1", "usuario": "ana"}', '{"registrada": true}', [('201', 'registrada, o false si ya estaba'), ('422', 'falta un campo')])
endpoint('GET', '/experimentos/{experimento}/resumen', 'Usuarios por grupo, SRM y, solo si el reparto está sano, la diferencia.',
         None, '{"usuarios": {"control": …, "tratamiento": …},\n "srm": {"chi2": …, "p": …},\n "valido": true,\n "resultado": {"diferencia": …, "bajo": …, "alto": …, "p": …}}',
         [('200', 'resumen'), ('409', 'faltan usuarios en algún grupo')])

# ---------------------------------------------------------------- dependencias e infraestructura
add('<h2 id="dependencias">Dependencias</h2>\n')
add(table(['Paquete', 'Versión', 'Para qué'], [
    ['numpy', '2.5.5', 'Simular y calcular.'], ['scipy', '1.18.1', 'La normal y la prueba χ².'],
    ['fastapi', '0.165.0', 'La API.'], ['uvicorn', '0.54.0', 'El servidor.'],
    ['pytest', '9.2.0', 'Las pruebas.'], ['httpx', '0.29.0', 'El cliente de pruebas de FastAPI.'],
]))
add(f'<p>Son las versiones que la serie verificó en PyPI el 26 de noviembre de 2026 para ML02. {DOC} Para esta guía no se volvieron a consultar.</p>\n')
add('<h2 id="infraestructura">La infraestructura</h2>\n')
add('<p>No hay contenedores. El estado del experimento vive en <code>experimentos.db</code>, un archivo de SQLite que crea la API: dos tablas, y la base misma impide contar dos veces.</p>\n')


def tablas():
    b = []
    for x, nombre, filas in [(20, 'exposiciones', ['experimento  PK', 'usuario      PK', "variante     control | tratamiento"]),
                             (400, 'compras', ['evento_id    PK', 'experimento', 'usuario'])]:
        b.append(f'<rect class="dg-layer" style="--c: var(--l-db)" x="{x}" y="16" width="350" height="110" rx="8"/>')
        b.append(text(x + 14, 40, nombre, 'dg-group'))
        for i, f_ in enumerate(filas):
            b.append(f'<text class="dg-small dg-mono" x="{x + 14}" y="{66 + 20 * i}" style="white-space:pre">{E(f_)}</text>')
    return svg('fml08t', 770, 142, 'Las dos tablas', 'exposiciones con clave experimento y usuario; compras con clave evento_id.', '\n'.join(b))


fig(8, tablas(), 'La clave de cada tabla es la regla: un usuario está expuesto una vez, una compra cuenta una vez.')
