# ML06, parte 1: objetivos, la excusa, el viaje corto y Antes de empezar.

add(objectives([
    'Cargar en Neo4j el grafo de ego-Facebook (4 039 personas, 88 234 amistades) y un grafo sintético con cuentas de miles de amistades.',
    'Escribir en Cypher la consulta de amigos de amigos y puntuar cada candidato con vecinos comunes, Jaccard y Adamic-Adar, con un tope en el segundo salto.',
    'Usar Graph Data Science para PageRank personalizado y Node Similarity, y medir todos los métodos escondiendo el 10&#8239;% de las aristas.',
    'Resolver la misma consulta sin base de grafos, con listas de amigos en Redis, y comparar resultados y latencia.',
    'Poner delante de la respuesta las reglas de privacidad (bloqueos, rechazos, listas privadas y cupo diario) y probarlas sin base de datos.',
]))

# ---------------------------------------------------------------- la excusa
add('<h2 id="excusa">La excusa</h2>\n')
add(f'<p>Amigos de amigos, sin revelar lo que no debes. Una red social quiere sugerirte personas que quizás conozcas. La respuesta está en el <dfn data-term="grafo">grafo</dfn>: si tienes varios amigos en común con alguien, es probable que lo conozcas. Esta guía construye eso en chico, sobre una red real anonimizada, y mide cuántas amistades que existen de verdad logra adivinar. La teoría está en <a href="{M48}#pymk">M48</a>.</p>\n')
add('<p>Hay tres problemas detrás de una frase tan simple. Cómo puntuar a un candidato: no todos los amigos en común dicen lo mismo. Cómo no leer media red para contestar una sola pregunta, porque un amigo con miles de amistades lo dispara. Y qué no se puede mostrar nunca, aunque el puntaje sea el más alto.</p>\n')


def arch():
    f = 'fml061'
    b = ['<rect class="dg-frame" x="8" y="8" width="756" height="470" rx="8"/>', text(20, 468, 'tu máquina', 'dg-group')]
    b.append(box(24, 48, 140, 46, 'tu terminal', 'uv run pymk …', 'client', 'terminal'))
    b.append(box(24, 250, 140, 46, 'curl', 'HTTP :8000', 'client', 'curl'))
    b.append('<g data-part="fallas"><rect class="dg-warnbox" x="24" y="340" width="140" height="44" rx="6"/>'
             + text(94, 359, 'fallas.py', 'dg-label', 'middle') + text(94, 374, 'hub, fuga, bloqueo, viejo', 'dg-tiny', 'middle') + '</g>')
    b.append('<g data-part="tests"><rect class="dg-box" x="24" y="400" width="140" height="44" rx="6"/>'
             + text(94, 419, 'tests/', 'dg-label', 'middle') + text(94, 434, 'pytest, juguetes', 'dg-tiny', 'middle') + '</g>')
    b.append('<rect class="dg-frame" x="190" y="32" width="200" height="412" rx="8"/>')
    b.append(text(202, 48, 'proceso de Python', 'dg-group'))
    items = [('cli', 'cli.py', 'service'), ('config', 'config.py', None), ('datos', 'datos.py', 'service'),
             ('cargar', 'cargar.py', 'db'), ('grafo', 'grafo.py', 'db'), ('listas', 'listas.py', 'cache'),
             ('medidas', 'medidas.py', 'service'), ('evaluar', 'evaluar, metricas, comparar', 'service'),
             ('reglas', 'reglas.py', 'warnbox'), ('servicio', 'servicio.py', 'service'), ('api', 'api.py', 'service')]
    for i, (part, lab, layer) in enumerate(items):
        y = 58 + i * 34
        if layer == 'warnbox':
            rect = f'<rect class="dg-warnbox" x="202" y="{y}" width="176" height="28" rx="6"/>'
        elif layer:
            rect = f'<rect class="dg-layer" style="--c: var(--l-{layer})" x="202" y="{y}" width="176" height="28" rx="6"/>'
        else:
            rect = f'<rect class="dg-box" x="202" y="{y}" width="176" height="28" rx="6"/>'
        b.append(f'<g data-part="{part}">{rect}' + text(290, y + 18, lab, 'dg-small', 'middle') + '</g>')
    b.append(box(430, 48, 140, 52, 'datos/', 'snap, grafo, informe', 'db', 'carpeta'))
    b.append(box(606, 48, 150, 52, 'SNAP', 'HTTPS, una vez', 'external', 'snap'))
    b.append(box(540, 170, 216, 56, 'Neo4j + GDS', 'bolt :57687, Docker', 'db', 'neo4j'))
    b.append(box(540, 290, 216, 56, 'Redis', ':56379, Docker', 'cache', 'redis'))
    b.append(edge(f, 'M164 71 H200'))
    b.append(edge(f, 'M378 142 H430 V102', dashed=False))
    b.append(edge(f, 'M606 74 H572'))
    b.append(edge(f, 'M378 176 H538'))
    b.append(edge(f, 'M378 244 H420 V310 H538'))
    b.append(edge(f, 'M164 273 H180 V414 H190'))
    b.append(edge(f, 'M164 362 H188'))
    b.append(edge(f, 'M164 422 H188'))
    for n, x, y in [(1, 182, 57), (2, 430, 128), (3, 588, 60), (4, 460, 162), (5, 460, 296), (6, 170, 320), (7, 176, 350), (8, 176, 410)]:
        b.append(pin(n, x, y))
    desc = ('A la izquierda, tu terminal, curl, fallas.py y las pruebas. En el centro, un proceso de Python con cli, config, datos, cargar, grafo, listas, '
            'medidas, evaluar, reglas, servicio y api. A la derecha, la carpeta datos, la descarga de SNAP, Neo4j con Graph Data Science y Redis, los dos en Docker. '
            'Ocho flechas numeradas: el comando, los archivos, la descarga, las consultas Cypher, las órdenes de Redis, curl contra la API, fallas.py y las pruebas.')
    return svg(f, 770, 486, 'Personas que quizás conozcas: qué corre dónde', desc, '\n'.join(b))


add(figure(arch(), '<b>Figura ML06.1.</b> Todo lo que vas a armar. A Internet solo van dos descargas: el grafo de SNAP y, la primera vez que arranca Neo4j, el plugin de Graph Data Science.', arch=True))
add('<p>Cada flecha numerada es una conversación entre dos piezas:</p>\n')
add(table(['#', 'De → a', 'Protocolo y formato', 'Ejemplo', 'Con qué permiso'], [
    ['1', 'terminal → <code>cli.py</code>', 'un proceso nuevo; argumentos como texto', '<code>uv run pymk evaluar</code>', 'tu usuario'],
    ['2', '<code>datos.py</code> → <code>datos/</code>', 'archivos de texto con un par por línea', '<code>facebook-visibles.tsv</code>', 'tu usuario'],
    ['3', 'SNAP → <code>datos/</code>', 'HTTPS, un <code>.txt.gz</code>', '<code>facebook_combined.txt.gz</code>', 'ninguno: es público'],
    ['4', '<code>grafo.py</code> → Neo4j', 'Bolt, consultas Cypher con parámetros', '<code>MATCH (a:Persona {id: $id})-[:AMIGO]-(c)</code>', 'usuario <code>neo4j</code>, contraseña de laboratorio, administrador de la base'],
    ['5', '<code>listas.py</code>, <code>reglas.py</code> → Redis', 'protocolo RESP, órdenes en tubería', '<code>SMEMBERS amigos:0</code>', 'sin contraseña, solo <code>127.0.0.1</code>'],
    ['6', 'curl → <code>api.py</code>', 'HTTP/1.1 con JSON', '<code>GET /v1/usuarios/0/sugerencias</code>', 'ninguno, por eso solo <code>127.0.0.1</code>'],
    ['7', '<code>fallas.py</code> → el paquete', '<code>import</code>', '<code>grafo.caminos(sesion, persona)</code>', 'tu usuario'],
    ['8', '<code>tests/</code> → el paquete', '<code>import</code>', '<code>reglas.MemoriaReglas()</code>', 'no tocan ninguna base'],
]))
add('<p>La frontera es tu máquina. Los tres puertos (57474 del navegador de Neo4j, 57687 de Bolt y 56379 de Redis) y el 8000 de la API escuchan en <code>127.0.0.1</code>. Las contraseñas son de laboratorio y están a la vista en el <code>compose.yaml</code>: no las reutilices.</p>\n')

add('<h3 id="excusa-viaje">El viaje, por adelantado</h3>\n')
add('<p>Del archivo de SNAP a una sugerencia. La versión con cada salto está en <a href="#viaje">El viaje de un dato</a>.</p>\n')
add(figure(flow('fml06v0', 'De las amistades a la sugerencia en ocho pasos',
                'Ocho cajas: descargar, esconder el diez por ciento, cargar en Neo4j, buscar a dos saltos, puntuar, filtrar por privacidad, recortar al cupo y responder con los amigos en común.',
                [('Descargar', 'SNAP, SHA-256'), ('Esconder', '10 % de aristas'), ('Cargar', 'Neo4j y Redis'), ('Dos saltos', 'con tope'),
                 ('Puntuar', 'Adamic-Adar, PPR'), ('Filtrar', 'bloqueos, rechazos'), ('Cupo', '20 por día'), ('Responder', 'en común')], 'db'),
           '<b>Figura ML06.2.</b> El camino de los datos.'))

# ---------------------------------------------------------------- antes de empezar
add('<h2 id="antes">Antes de empezar</h2>\n')
add('<h3 id="ae-repaso">Lo que viene de ML00, ML01, ML02 y ML04</h3>\n')
add('<p>Cuatro ideas de las guías anteriores vuelven. Esta guía trae todo su código, así que funciona sola.</p>\n')
add(figure(cards('fml06r', 'Lo que vuelve de las guías anteriores', 'Cuatro tarjetas: esconder para examinar, lo popular como línea base, Jaccard entre conjuntos y candidatos antes de ordenar.', [
    ('Esconder para examinar', 'El pasado entrena y el futuro examina (ML00).', 'Aquí no hay fechas: se esconden aristas al azar.'),
    ('Lo popular', 'La línea base que hay que superar (ML01).', 'Las cuentas con más amistades que todavía no son tus amigas.'),
    ('Jaccard', 'Ítems parecidos por quién los compra (ML02).', 'Personas parecidas por quiénes son sus amigos.'),
    ('Candidatos', 'Primero juntar, después ordenar (ML04).', 'El segundo salto junta candidatos; el puntaje los ordena.'),
], 'db'), '<b>Figura ML06.R.</b> Lo que vuelve, y dónde.'))
add(table(['Idea', 'Dónde se explica'], [
    ['Partir en entrenamiento y prueba', f'<a href="{ML0}#ae-particion">ML00, El pasado entrena y el futuro examina</a>'],
    ['Lo popular', f'<a href="{ML1}#ae-popular">ML01, Cuatro maneras de contar lo popular</a>'],
    ['Intervalos y diferencia pareada', f'<a href="{ML1}#ae-bootstrap">ML01, El bootstrap</a> y <a href="{ML1}#ae-pareada">la diferencia pareada</a>'],
    ['Jaccard', f'<a href="{M44}#coseno">M44, medidas de parecido</a>'],
    ['Generar candidatos y ordenar', f'<a href="{ML4}">ML04</a>'],
]))

add('<h3 id="ae-instalar">Qué tienes que tener instalado</h3>\n')
add(table(['Herramienta', 'Para qué', 'Cómo comprobarlo'], [
    ['Git Bash, solo en Windows', 'Los comandos son de bash.', '<code>bash --version</code>'],
    ['uv', 'Instala Python 3.13 y las dependencias.', '<code>uv --version</code>'],
    ['Docker con Compose', 'Neo4j y Redis. Reserva unos 2 GB de memoria para Neo4j.', '<code>docker compose version</code>'],
    ['curl', 'Llamar a la API.', '<code>curl --version</code>'],
]))
add(f'<p>La terminal y uv se explican en <a href="{ML0}#ae-terminal">ML00</a>; Docker, en <a href="{ML1}#ae-docker">ML01</a>. Crea la carpeta:</p>\n')
add(code('bash', 'mkdir ml06-neo4j\ncd ml06-neo4j'))

add('<h3 id="ae-lamina">Los términos de la guía</h3>\n')
add(figure(plate('fml06l', 'Lámina ML06.A: los términos del grafo',
                 'Doce términos en una rejilla: nodo y arista, grado, segundo salto, vecinos comunes, Jaccard, Adamic-Adar, PageRank personalizado, proyección de GDS, predicción de enlaces, tope, lista de adyacencia y filtro de privacidad.',
                 [('Nodo y arista', 'persona, amistad'), ('Grado', 'cuántos amigos'), ('Segundo salto', 'amigo de amigo'),
                  ('Vecinos comunes', '|N(a) ∩ N(b)|'), ('Jaccard', 'común / unión'), ('Adamic-Adar', 'Σ 1 / ln grado'),
                  ('PageRank personal', 'caminata a casa'), ('Proyección GDS', 'copia en memoria'), ('Predecir enlaces', 'aristas ocultas'),
                  ('Tope', 'leer a lo sumo n'), ('Lista de adyacencia', 'amigos:0 → {…}'), ('Filtro', 'después del puntaje')], 'db'),
            '<b>Lámina ML06.A.</b> Los doce términos de la guía.'))
add(plate_key([
    ('Nodo y arista', 'Cada persona es un nodo y cada amistad, una arista sin dirección.', 'ae-grafo', 'El grafo'),
    ('Grado', 'Cuántas aristas tiene un nodo. En redes reales, muy desparejo.', 'ae-grafo', 'El grafo'),
    ('Segundo salto', 'Los amigos de tus amigos que todavía no son tus amigos.', 'ae-tope', 'El segundo salto'),
    ('Vecinos comunes', 'Cuántos amigos comparten dos personas.', 'ae-medidas', 'Tres medidas'),
    ('Jaccard', 'Los comunes divididos por todos los amigos de los dos.', 'ae-medidas', 'Tres medidas'),
    ('Adamic-Adar', 'Suma de 1 / ln(grado) de cada amigo en común: el popular pesa menos.', 'ae-medidas', 'Tres medidas'),
    ('PageRank personalizado', 'Qué parte del tiempo pasa en cada persona una caminata que vuelve a casa.', 'ae-ppr', 'La caminata'),
    ('Proyección de GDS', 'Una copia del grafo en memoria sobre la que corren los algoritmos.', 'ae-ppr', 'La caminata'),
    ('Predicción de enlaces', 'Esconder aristas y ver cuántas adivina cada método.', 'ae-ocultar', 'Esconder aristas'),
    ('Tope', 'Cuántos amigos se leen de cada amigo intermedio.', 'ae-tope', 'El segundo salto'),
    ('Lista de adyacencia', 'Para cada persona, el conjunto de sus amigos.', 'ae-redis', 'Sin base de grafos'),
    ('Filtro de privacidad', 'Reglas que quitan candidatos sin importar su puntaje.', 'ae-privacidad', 'Lo que no se puede mostrar'),
]))


def grafo_fig(fid, titulo, desc, extra=''):
    pts = {'Ana': (90, 110), 'Carla': (280, 50), 'Diego': (280, 170), 'Luis': (480, 110), 'Eva': (660, 170), 'Teo': (660, 110)}
    ar = [('Ana', 'Carla'), ('Ana', 'Diego'), ('Carla', 'Luis'), ('Diego', 'Luis'), ('Carla', 'Teo'), ('Diego', 'Eva'), ('Diego', 'Teo')]
    b = []
    for a, c in ar:
        (x1, y1), (x2, y2) = pts[a], pts[c]
        b.append(f'<line class="dg-edge" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"/>')
    b.append(f'<line class="dg-feedback" x1="{pts["Ana"][0]}" y1="{pts["Ana"][1]}" x2="{pts["Luis"][0]}" y2="{pts["Luis"][1]}"/>')
    for n, (x, y) in pts.items():
        cls = 'dg-warnbox' if n == 'Ana' else ('dg-ok' if n == 'Luis' else 'dg-box')
        b.append(f'<rect x="{x - 40}" y="{y - 18}" width="80" height="36" rx="10" style="fill: var(--bg)"/>')
        b.append(f'<rect class="{cls}" x="{x - 40}" y="{y - 18}" width="80" height="36" rx="10"/>' + text(x, y + 5, n, 'dg-label', 'middle'))
    b.append(text(285, 100, '¿se conocen?', 'dg-tiny', 'middle'))
    b.append(extra)
    return svg(fid, 770, 240, titulo, desc, '\n'.join(b))


add('<h3 id="ae-grafo">El grafo</h3>\n')
add(analogy('Un mapa de quién saludó a quién en una fiesta. Cada persona es un punto y cada saludo, una raya. Para saber a quién presentarle a alguien no miras caras: miras las rayas.'))
add(f'<p>Un <dfn data-term="grafo">grafo</dfn> tiene nodos (personas) y aristas (amistades). El <b>grado</b> de un nodo es cuántas aristas tiene. En esta guía la amistad es mutua: la arista no tiene dirección. En Neo4j toda relación se guarda con una dirección, así que se crea en un sentido cualquiera y se consulta sin flecha: <code>(a)-[:AMIGO]-(b)</code>. Está en <a href="{M48}#grafo">M48</a>.</p>\n')
add(figure(grafo_fig('fml06g', 'Un grafo social de juguete', 'Ana es amiga de Carla y Diego; Luis es amigo de Carla y Diego. Carla también es amiga de Teo; Diego, de Eva y de Teo. La línea punteada pregunta si Ana y Luis se conocen.'),
           '<b>Figura ML06.3.</b> Ana y Luis no son amigos, pero comparten dos: Carla y Diego.'))

add('<h3 id="ae-medidas">Tres medidas de un par</h3>\n')
add(analogy('Coincidir con alguien en el cumpleaños de tu prima de tres amigos dice mucho; coincidir en el concierto de un estadio dice casi nada. El mismo "tenemos a alguien en común" pesa distinto según cuánta gente tenga ese alguien.'))
add(f'<p>Para el par Ana y Luis, con Carla (grado 3) y Diego (grado 4) en común, hay tres cuentas. <dfn data-term="adamic-adar">Adamic-Adar</dfn> pesa menos al que conoce a todos. Jaccard es el de los conjuntos de <a href="{M44}#coseno">M44</a>.</p>\n')
add(table(['Medida', 'Cuenta con la figura ML06.3', 'Resultado'], [
    ['Vecinos comunes', 'Carla y Diego', '2'],
    ['Jaccard', '2 comunes / (2 de Ana + 2 de Luis − 2) = 2 / 2', '1.0'],
    ['Adamic-Adar', '1 / ln 3 + 1 / ln 4 = 0.910 + 0.721', '1.632'],
]))
add(callout('def', 'Matemática de por medio: el logaritmo natural', f'<p><code>ln</code> crece despacio: ln 3 = 1.10, ln 50 = 3.91, ln 5 000 = 8.52. Un amigo en común de grado 3 aporta 0.91; uno de grado 5 000, 0.12. Con 1 / grado aportarían 0.33 y 0.0002: la diferencia sería demasiado brusca. Ver <a href="{M48}#vecinos">M48, sección 48.3</a>, donde el mismo par con Diego de grado 50 da 1.166, el número que comprueba la prueba del paso 3.</p>'))

add(figure(ficha('fml06k1', 'Adamic-Adar', 'Dos personas y las listas de amigos de cada amigo en común.', 'Suma 1 / ln(grado) de cada amigo que comparten.', 'Un puntaje por candidato; más alto, más probable.', ['en común: Carla (grado 3), Diego (grado 4)', '1 / ln 3 + 1 / ln 4 = 1.632'], 'Un amigo que conoce a todos pesa igual que uno cercano.', 'personas/grafo.py y personas/medidas.py, paso 3.'), '<b>Figura ML06.F1.</b> La ficha de la medida por defecto.'))

add('<h3 id="ae-tope">El segundo salto y su tope</h3>\n')
add(analogy('Pedirle a cada amigo su agenda completa para buscar conocidos. Con amigos normales, son unas páginas. Si uno es el repartidor de medio barrio, su agenda es más larga que todas las demás juntas, y casi nadie de ahí te interesa.'))
add(f'<p>Para encontrar amigos de amigos se lee la lista de cada amigo. Con 20 amigos de 20 amigos son 400 aristas. Con un amigo de 4 000, son unas 4 380. El <b>tope</b> es leer como mucho n amistades de cada amigo (200 aquí): pierde algunos candidatos de las cuentas enormes, que son los peores, y acota el trabajo. Está en <a href="{M48}#explosion">M48</a>.</p>\n')
add(figure(compare('fml06e', 'El tope del segundo salto', 'Dos columnas: sin tope, 19 amigos de 20 y uno de 4 000 suman unas 4 380 aristas; con tope de 200, suman unas 580.',
                   ['19 amigos de 20: 380 aristas', '1 amigo de 4 000: 4 000 aristas', 'total: unas 4 380', '', 'casi todo sale de una sola cuenta'],
                   ['19 amigos de 20: 380 aristas', '1 amigo de 4 000: lee 200', 'total: unas 580', '', 'trabajo acotado por amigo'], 'Sin tope', 'Con tope 200'),
           '<b>Figura ML06.4.</b> La cuenta a mano de la falla 1. Los números de tu grafo salen en esa sección.'))

add(figure(ficha('fml06k2', 'el tope', 'Los amigos de una persona y sus listas.', 'Lee como mucho 200 amistades de cada amigo.', 'Candidatos con un trabajo acotado.', ['19 amigos de 20 y 1 de 4 000', 'sin tope: 4 380 aristas   con tope: 580'], 'Una sola cuenta enorme decide cuánto tarda la petición.', 'personas/grafo.py y personas/listas.py, pasos 3 y 5.'), '<b>Figura ML06.F2.</b> La ficha del tope.'))

add('<h3 id="ae-ppr">La caminata aleatoria y GDS</h3>\n')
add(analogy('Un turista perdido que sale de tu casa, camina al azar por las calles y, cada tanto, vuelve a tu casa a empezar de nuevo. Los lugares donde más tiempo pasa son los de tu barrio, aunque no sean vecinos directos.'))
add(f'<p>El <dfn data-term="pagerank-personalizado">PageRank personalizado</dfn> da un puntaje a todo el grafo desde el punto de vista de una persona: es la fracción del tiempo que pasa en cada nodo una caminata que, en cada paso, sigue a un amigo al azar o vuelve a casa. A diferencia de las tres medidas, ve más allá de dos saltos. <b>Graph Data Science</b> (GDS) es el plugin de Neo4j que lo calcula: primero <b>proyecta</b> el grafo, una copia compacta en memoria, y después corre el algoritmo sobre la copia. En GDS el parámetro se llama <code>dampingFactor</code> (la probabilidad de seguir, 0.85 por defecto {DOC}), así que la de volver a casa es 0.15, el α de <a href="{M48}#ppr">M48</a>.</p>\n')
add(figure(flow('fml06p', 'Cómo se calcula el PageRank personalizado en GDS',
                'Cuatro cajas: proyectar el grafo en memoria, elegir la persona como origen, repetir la cuenta veinte veces y ordenar los puntajes sin los amigos.',
                [('Proyectar', 'gds.graph.project'), ('Origen', 'sourceNodes: [Ana]'), ('Iterar', '20 veces'), ('Ordenar', 'sin sus amigos')], 'gpu'),
           '<b>Figura ML06.5.</b> Los algoritmos de GDS corren sobre la proyección, no sobre la base: si la base cambia, hay que proyectar de nuevo.'))

add(figure(ficha('fml06k3', 'PageRank personalizado', 'La proyección del grafo y una persona de origen.', 'Camina al azar y vuelve a casa con probabilidad 0.15.', 'Un puntaje por persona alcanzada.', ['sourceNodes: [Ana]', 'dampingFactor: 0.85   maxIterations: 20'], 'Quien no comparte ningún amigo queda siempre en cero.', 'personas/grafo.py, paso 3.'), '<b>Figura ML06.F3.</b> La ficha de la caminata.'))

add('<h3 id="ae-ocultar">Esconder aristas para examinar</h3>\n')
add(analogy('Un examen de memoria: tapas una de cada diez amistades en el papel y le pides a alguien que, mirando el resto, adivine cuáles faltan.'))
add(f'<p>No hay fechas en este grafo, así que no se puede partir por tiempo como en ML00. Se esconde el 10&#8239;% de las aristas al azar, con semilla: el método solo ve las visibles y la nota es qué parte de las escondidas de una persona aparece en sus 10 primeras sugerencias. Es la <dfn data-term="link-prediction">predicción de enlaces</dfn>. No se esconde nunca la última arista de alguien.</p>\n')
add(figure(flow('fml06o', 'Esconder, predecir y contar', 'Cuatro cajas: todas las aristas; se apartan el diez por ciento; el método ve el noventa restante; se cuenta cuántas escondidas adivinó.',
                [('Todas', '88 234 amistades'), ('Apartar', '8 823 ocultas'), ('Predecir', 'ver 79 411'), ('Contar', 'recall@10')], 'service'),
           '<b>Figura ML06.6.</b> Los números de ego-Facebook: 88 234 × 10 % = 8 823.4, redondeado a 8 823.'))
add(callout('fail', 'El límite de esta prueba', '<p>Las aristas escondidas al azar son amistades que ya existían, no amistades futuras. Si el método depende de amigos en común, una arista escondida dentro de un grupo muy unido es fácil. En producción se parte por fecha y se mide aceptaciones de la sugerencia.</p>'))

add('<h3 id="ae-redis">Sin base de grafos: listas en Redis</h3>\n')
add(analogy('En lugar de un mapa, una libreta: una página por persona con los nombres de sus amigos. Para hallar amigos de amigos abres las páginas de tus amigos y cuentas nombres repetidos. El trabajo de cruzar lo haces tú, no el mapa.'))
add(f'<p>Redis guarda un <b>conjunto</b> por persona, <code>amigos:&lt;id&gt;</code>. La consulta baja primero los amigos, después sus conjuntos en una sola ida y vuelta (una <i>tubería</i>), y cuenta en Python. Es el modelo de listas que usan los almacenes como <a href="{M48}#almacenar">TAO</a>: la base guarda listas y los saltos los hace el servicio.</p>\n')
add(figure(compare('fml06d', 'Quién hace los saltos', 'A la izquierda, Neo4j recorre el grafo y devuelve candidatos ya puntuados. A la derecha, Redis devuelve listas y Python las cruza.',
                   ['una consulta Cypher', 'la base recorre y agrupa', 'vuelven 10 candidatos', '', 'los datos viajan una vez'],
                   ['SMEMBERS amigos:0', 'tubería: SCARD y SRANDMEMBER', 'Python cuenta y ordena', '', 'viajan las listas enteras'], 'Neo4j', 'Redis', bad_left=False),
           '<b>Figura ML06.7.</b> El mismo resultado, con el trabajo repartido distinto.'))

add('<h3 id="ae-privacidad">Lo que no se puede mostrar</h3>\n')
add(analogy('Un portero que revisa la lista antes de dejar pasar. No le importa qué tan buen invitado parezca: si está en la lista de prohibidos, no entra.'))
add(f'<p>Una sugerencia equivocada en un feed es un video que no interesa. En un recomendador de personas puede ser mostrarle a alguien la cuenta nueva de quien huyó de él. Las reglas van <b>después</b> del puntaje y no las decide el modelo: bloqueos en las dos direcciones, rechazos, listas de amigos privadas (que tampoco se usan para explicar) y un cupo por día. Está en <a href="{M48}#danos">M48, sección 48.11</a>.</p>\n')
add(figure(flow('fml06f', 'El orden de los filtros', 'Cuatro cajas: candidatos puntuados, quitar bloqueados y rechazados, recortar al cupo del día y armar la explicación sin nombrar listas privadas.',
                [('Candidatos', 'se piden 5 × k'), ('Quitar', 'bloqueo, rechazo'), ('Cupo', '20 por día'), ('Explicar', 'sin privados')], 'service'),
           '<b>Figura ML06.8.</b> Se piden candidatos de más porque los filtros tachan algunos.'))
add(figure(ficha('fml06k4', 'el filtro de privacidad', 'Candidatos puntuados y lo que se sabe de la persona.', 'Quita bloqueados y rechazados, y recorta al cupo.', 'La lista que se puede mostrar.', ['candidatos [2, 3, 5], bloqueado {3}', 'salen [2, 5]'], 'La persona bloqueada recibe la cuenta de quien la bloqueó.', 'personas/reglas.py y personas/servicio.py, pasos 6 y 7.'), '<b>Figura ML06.F4.</b> La ficha del filtro.'))
