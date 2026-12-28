# ML06, parte 3: viaje, decisiones, cómo comprobar, limitaciones, repositorio y conectar.

# ---------------------------------------------------------------- viaje
add('<h2 id="viaje">El viaje de un dato</h2>\n')
add('<p>Una amistad de ego-Facebook, del archivo a una sugerencia servida por HTTP, y un bloqueo que la quita.</p>\n')
add(figure(seq('fml06q', 'El viaje de las amistades hasta una sugerencia',
               'La terminal prepara los datos: datos.py lee el archivo de SNAP, esconde el diez por ciento y escribe los archivos. cargar.py los manda a Neo4j. '
               'Con la API arriba, curl pide sugerencias; la API lee las reglas en Redis, pide cincuenta candidatos a Neo4j, filtra, reserva el cupo en Redis y responde. '
               'Luego curl bloquea a una persona y la API guarda las dos direcciones en Redis.',
               [('t', 'terminal'), ('d', 'datos.py'), ('n', 'Neo4j'), ('a', 'api.py'), ('r', 'Redis'), ('c', 'curl')],
               [('t', 'd', 'pymk preparar', 'req'), ('d', 'd', 'esconder 10 %', 'req'), ('d', 'n', 'UNWIND $pares', 'req'),
                ('cut', 'la API arranca'),
                ('c', 'a', 'GET sugerencias', 'req'), ('a', 'r', 'leer reglas', 'req'), ('r', 'a', 'conjuntos', 'res'),
                ('a', 'n', '50 candidatos', 'req'), ('n', 'a', 'ids ordenados', 'res'),
                ('a', 'r', 'reservar cupo', 'req'), ('a', 'n', 'amigos de cada uno', 'req'), ('a', 'c', '200, items', 'res'),
                ('cut', 'un bloqueo'),
                ('c', 'a', 'POST bloqueos', 'req'), ('a', 'r', 'MULTI, dos SADD', 'req'), ('a', 'c', '201', 'res')]),
              '<b>Figura ML06.16.</b> El viaje completo. El grafo vive en Neo4j; lo que se puede mostrar se decide con lo que dice Redis.'))
add(table(['Paso', 'De → a', 'Qué viaja', 'Dónde queda'], [
    ['1', 'SNAP → <code>datos.py</code>', 'el <code>.txt.gz</code>', '<code>datos/snap/</code>'],
    ['2', '<code>datos.py</code> → <code>datos/</code>', 'pares visibles y ocultos', '<code>datos/grafo/*.tsv</code>'],
    ['3', '<code>cargar.py</code> → Neo4j', 'lotes de 5 000 pares', 'el volumen <code>neo4j-datos</code>'],
    ['4', 'curl → <code>api.py</code>', 'la persona, <code>k</code> y el método', 'nada'],
    ['5', '<code>api.py</code> → Redis', 'lectura de bloqueos, rechazos y privados', 'Redis, en memoria'],
    ['6', '<code>api.py</code> → Neo4j', 'la consulta Cypher o la llamada a GDS', 'la proyección, en memoria de Neo4j'],
    ['7', '<code>api.py</code> → Redis', 'los ids mostrados hoy', '<code>mostrados:&lt;persona&gt;:&lt;día&gt;</code>, dos días'],
    ['8', '<code>api.py</code> → curl', 'ids y amigos en común', 'en la pantalla de quien pidió'],
]))

# ---------------------------------------------------------------- decisiones
add('<h2 id="decisiones">Decisiones guiadas</h2>\n')
add('<p>Ocho decisiones de diseño de esta guía, en el orden en que aparecen. Cada una explica por qué y enlaza a la sección que la desarrolla.</p>\n')
add(predict('ml06-neo4j'))

# ---------------------------------------------------------------- comprueba
add('<h2 id="comprueba">Cómo comprobar que funciona</h2>\n')
add('<h3 id="comprueba-pruebas">Las pruebas, con ejemplos resueltos a mano</h3>\n')
add(step_map('tests', 'El código de los siete pasos.', '22 pruebas en verde.', 'Cada cuenta a mano queda fijada.', '<a href="#ae-medidas">Tres medidas</a>', 'unos 20 min'))
add('<p>Las pruebas usan juguetes de cuatro a cien nodos. Ninguna necesita Neo4j, Redis ni los datos descargados.</p>\n')
add(figure(flow('fml06t', 'Qué prueba cada archivo', 'Cinco cajas: medidas, datos, métricas, reglas y API, con la cantidad de pruebas de cada una.',
                [('medidas', '4 pruebas'), ('datos', '5 pruebas'), ('métricas', '4 pruebas'), ('reglas', '5 pruebas'), ('api', '4 pruebas')], 'service'),
           '<b>Figura ML06.17.</b> 4 + 5 + 4 + 5 + 4 = 22.'))
add(W('python', 'tests/test_medidas.py', 'Fija el ejemplo de M48, Jaccard y el desempate.', '<code>uv run pytest</code>.', 'Juguetes en el archivo.', 'Cuatro pruebas en verde.', 'tests medidas',
      ['Armar el par Ana y Luis con sus dos amigos en común.', 'Comprobar Adamic-Adar, los excluidos, Jaccard y el orden.'],
      [('import math', [('AMIGOS_ANA = ', 'Ana es amiga de Carla (3) y Diego (4).'), ('GRADOS = ', 'Carla tiene 3 amigos y Diego, 50: los grados de M48.')]),
       ('def test_el_ejemplo_de_m48', [('pytest.approx(1.166', '0.910 + 0.256 = 1.166, el número de M48.'), ('def test_no_sugiere', 'Ni Ana ni sus amigos salen como candidatos.'), ('def test_ordenar', 'A igual puntaje gana el id menor.')])]))
add(W('python', 'tests/test_datos.py', 'Comprueba el generador y el corte de examen.', '<code>uv run pytest</code>.', 'Grafos generados con semillas fijas.', 'Cinco pruebas en verde.', 'tests datos',
      ['Sin reconectar, el anillo es regular.', 'Reconectar no cambia la cantidad de aristas.', 'Los famosos tienen su grado.', 'Esconder no aísla a nadie y se repite con la semilla.'],
      [('import random', [('def grados', 'Cuenta amistades por nodo.')]),
       ('def test_sin_reconexion', [('len(aristas) == 20', '10 nodos × 4 vecinos / 2 = 20.'), ('len(aristas) == 300', '100 × 6 / 2 = 300, aunque la mitad se reconecte.')]),
       ('def test_los_famosos', [('g[50] == 30', 'Cada famoso recibe exactamente sus seguidores.'), ('len(ocultas) == 10', '50 × 4 / 2 = 100 aristas; el 10&#8239;% son 10.'), ('set(grados(visibles)) == ', 'Todo nodo conserva al menos una arista.')])]))
add(W('python', 'tests/test_metricas.py', 'Comprueba recall, precisión, intervalo y diferencia pareada.', '<code>uv run pytest</code>.', 'Listas de juguete.', 'Cuatro pruebas en verde.', 'tests evaluar',
      ['Una de dos ocultas está en la lista.', 'Sin variación, el intervalo es un punto.', 'Las listas deben tener el mismo largo.'],
      [('import pytest', [('metricas.recall(', 'La lista [1, 2, 3] acierta el 2 de {2, 9}.'), ('== 0.1', 'Precisión en 10: un acierto entre diez lugares.'), ('(0.5, 0.5)', 'Todos iguales: toda muestra da la misma media.'), ('pytest.raises(ValueError)', 'Restar persona por persona exige las mismas personas.')])]))
add(W('python', 'tests/test_reglas.py', 'Fija las reglas de privacidad.', '<code>uv run pytest</code>.', 'Un almacén en memoria.', 'Cinco pruebas en verde.', 'tests reglas',
      ['Bloquear y rechazar valen en las dos direcciones.', 'Nadie se ve a sí mismo.', 'La explicación no nombra privados ni bloqueados.', 'El cupo no cuenta dos veces.'],
      [('from personas', [('def test_el_bloqueo', 'La prueba que atrapa la falla 3.'), ('def test_la_explicacion', '3 es privado y 4 está bloqueado: quedan 2 y 5.'), ('def test_el_cupo', 'Con cupo 2 entran 10 y 11; 12 queda fuera también la segunda vez.')])]))
add(W('python', 'tests/test_api.py', 'Prueba la API entera con una fuente de juguete.', '<code>uv run pytest</code>.', 'Peticiones del <code>TestClient</code>.', 'Cuatro pruebas en verde.', 'tests api servicio',
      ['Cambiar la fuente y el almacén por juguetes.', 'Pedir sugerencias, ocultar una lista, bloquear y mandar parámetros malos.'],
      [('import pytest', [('class FuenteDeJuguete', 'Devuelve dos candidatos para la persona 1, sin Neo4j.')]),
       ('@pytest.fixture', [('dependency_overrides', 'FastAPI usa el servicio de juguete en lugar del real.')]),
       ('def test_sugiere', [('[{"id": 2, "en_comun": [3, 4]}', 'Con 2 comparte a 3 y 4; con 5, a nadie.'), ('almacen.ocultar_lista(3)', '3 oculta su lista: deja de nombrarse.'), ('status_code == 201', 'El bloqueo de 2 a 1 quita a 2 de las sugerencias de 1.'), ('def test_parametros', 'Tres peticiones mal formadas, tres 422.')])]))
add(try_('uv run pytest -q', '<code>22 passed</code>. Puede aparecer una advertencia de <code>TestClient</code> sobre <code>httpx</code>: no cambia el resultado.'))
add(errs([('ModuleNotFoundError: No module named \'httpx\'', 'instalaste sin el grupo <code>dev</code>; <code>uv sync</code> lo incluye por defecto.'), ('fixture \'cliente\' not found', 'copiaste las funciones sin las dos <code>@pytest.fixture</code>.')]))

# ---------------------------------------------------------------- fallas
add('<h3 id="comprueba-fallas">Las fallas, a propósito</h3>\n')
add(step_map('fallas neo4j redis', 'Los dos grafos cargados y las listas de Redis.', 'Cuatro comportamientos que viste romperse.', 'Cada regla anterior tiene ahora una razón visible.', '<a href="#ae-privacidad">Lo que no se puede mostrar</a>', 'unos 30 min'))
add('<p>Antes: <code>uv run pymk cargar</code> y <code>uv run pymk listas</code>. Cada escenario deshace lo que ensucia.</p>\n')
add(W('python', 'fallas.py', 'Provoca las cuatro fallas, una por vez.', 'Tú, con <code>uv run python fallas.py hub</code>.', 'El nombre de la falla.', 'Lo que pasa, impreso.', 'fallas neo4j redis',
      ['Medir el segundo salto de un seguidor de un famoso.', 'Medir PPR con y sin las aristas ocultas en la proyección.', 'Guardar un bloqueo en una sola dirección.', 'Crear una amistad solo en Neo4j.', 'Elegir el escenario por el argumento.'],
      [('"""', [('famoso = ', 'El primer famoso del grafo sintético: id 120 000.'), ('grafo.caminos', 'Cuántas aristas leería el segundo salto sin tope.'), ('for tope in', 'La misma consulta, sin tope y con 200.')]),
       ('def fuga', [('for con_ocultas', 'Dos corridas iguales salvo por la proyección.'), ('grafo.soltar', 'La proyección con fuga no debe quedar para después.')]),
       ('def bloqueo', [('r.sadd(f"bloqueo:{ana}"', 'La versión rota escribe solo en la clave de quien bloquea.'), ('s.bloquear(ana, luis)', 'La versión correcta escribe las dos.')]),
       ('def viejo', [('CREATE (a)-[:AMIGO]->(b)', 'La amistad llega a Neo4j y nadie avisa a Redis.'), ('finally:', 'Se borra la amistad inventada aunque algo falle.')]),
       ('ESCENARIOS = ', [('ESCENARIOS = ', 'Un nombre por falla.')])]))


def antes_despues(fid, title, desc, left, right, n, cap):
    add(figure(compare(fid, title, desc, left, right, 'Falla', 'Arreglo'), f'<b>Figura ML06.{n}.</b> {cap}'))


antes_despues('fml06x1', 'El hub dispara el segundo salto', 'Sin tope se leen todas las amistades de la cuenta famosa; con tope, doscientas.',
              ['el segundo salto lee ~4 000 aristas', 'de una sola cuenta', 'casi todas inútiles'], ['lee 200 de cada amigo', 'trabajo acotado', 'pierde pocos candidatos'], 18, 'Falla 1: el nodo enorme.')
add(fail(1, 'el nodo de grado enorme', '<code>uv run python fallas.py hub</code>.',
         'Imprime cuántos amigos tiene la persona y cuántas aristas tiene su segundo salto, que incluye las 4 000 del famoso. Luego, el tiempo sin tope y con tope 200, y cuántas de las 10 sugerencias coinciden. El tiempo sin tope debería ser mayor; repite dos veces, porque la primera corre con el caché frío.',
         'Con millones de seguidores, una sola petición así ocupa la base para todos.', 'No cambia datos.', before='Carga los grafos.'))
antes_despues('fml06x2', 'La fuga de las aristas escondidas', 'Si la proyección incluye las aristas escondidas, el método ve la respuesta del examen.',
              ['proyección: AMIGO y OCULTA', 'el método ve la respuesta', 'la nota sube sola'], ['proyección: solo AMIGO', 'el método adivina', 'la nota es la real'], 19, 'Falla 2: el examen con las respuestas.')
add(fail(2, 'las aristas escondidas en la proyección', '<code>uv run python fallas.py fuga</code>.',
         'Dos líneas de recall@10 de PPR sobre las mismas 50 personas. La de "con fuga" debería ser mayor: PageRank excluye de la lista a los amigos según <code>AMIGO</code>, así que las ocultas siguen siendo candidatas y ahora están a un salto.',
         'Es la fuga de datos típica de la predicción de enlaces: la métrica se ve excelente y en producción no.', 'El script suelta la proyección con fuga.'))
antes_despues('fml06x3', 'El bloqueo de una sola dirección', 'Guardado en una sola clave, quien fue bloqueado sigue viendo a quien bloqueó.',
              ['bloqueo:0 = {luis}', 'bloqueo:luis = vacío', 'Luis todavía ve a 0'], ['bloqueo:0 = {luis}', 'bloqueo:luis = {0}', 'ninguno ve al otro'], 20, 'Falla 3: el bloqueo que se cuela.')
add(fail(3, 'un bloqueo que se cuela', '<code>uv run python fallas.py bloqueo</code>.',
         'Con el bloqueo en una dirección, la línea dice <code>True</code> si 0 está entre las 20 sugerencias de la otra persona; con las dos, <code>False</code>. Si la primera ya dice <code>False</code>, 0 no estaba en ese top 20 y la falla no se ve: la prueba <code>test_el_bloqueo_vale_en_las_dos_direcciones</code> sí la cubre.',
         'Es el caso peligroso: la persona bloqueada recibe la cuenta de quien la bloqueó.', 'El script borra las claves que escribió.'))
antes_despues('fml06x4', 'Las listas viejas de Redis', 'La amistad nueva está en Neo4j y no en las listas; Redis la sigue sugiriendo.',
              ['Neo4j: ya son amigos', 'Redis: no se enteró', 'sugiere a un amigo'], ['cada cambio escribe en los dos', 'o se sirve desde uno solo', 'más un reproceso periódico'], 21, 'Falla 4: dos copias que se separan.')
add(fail(4, 'Redis viejo', '<code>uv run python fallas.py viejo</code>.',
         'Neo4j responde <code>False</code>: ya no sugiere a quien ahora es amigo. Redis responde <code>True</code> si esa persona sigue entre sus 10 primeras; con el tope 200 y los empates puede no estar.',
         'Dos copias de un dato se separan el día que una escritura falla a la mitad (<a href="../modules/m07-mensajeria.html#outbox">M07</a> muestra el patrón outbox).', 'El script borra la amistad que creó.'))

# ---------------------------------------------------------------- informe
add('<h3 id="comprueba-informe">El informe, leído con sus intervalos</h3>\n')
add(step_map('evaluar carpeta', 'Los CSV del paso 4 y las latencias del paso 5.', 'Un método elegido para la API, con su razón.', 'La decisión sale de tus números.', '<a href="#ae-ocultar">Esconder aristas</a>', 'unos 20 min'))
add('<p>Copia tus resultados. No hay valores de referencia: esta guía no se ejecutó.</p>\n')
filas = [[m, '', '', '', ''] for m in ('popular', 'comunes', 'jaccard', 'adamic_adar', 'ppr', 'similitud')]
add(table(['Método', 'recall@10 facebook', 'diferencia contra popular [IC 95&#8239;%]', 'recall@10 sintetico', 'diferencia [IC 95&#8239;%]'], filas))
add(table(['Almacén', 'p50 ms', 'p99 ms', 'listas idénticas sin tope'], [['Neo4j', '', '', ''], ['Redis', '', '', '']]))
add('<p>Tres lecturas. Si el intervalo de la diferencia contra lo popular no cruza el cero, el método aporta. Si dos métodos tienen intervalos que se pisan, elige el más barato de servir. Y compara las dos redes: el grafo sintético es un anillo con azar, sin comunidades como las reales, así que lo que gane ahí no se traslada sin más.</p>\n')

# ---------------------------------------------------------------- limitaciones
add(done(['22 pruebas en verde.', 'Cuatro fallas vistas y deshechas.', 'Un informe con tus números.'], 'uv run pytest -q', '<code>22 passed</code>.'))
add('<h2 id="limitaciones">Limitaciones</h2>\n')
add('''<ul>
<li><b>Es un solo nodo.</b> No hay <a href="../modules/m48-grafos-amigos.html#particionar">partición del grafo</a> ni réplicas.</li>
<li><b>No hay entrenamiento de ranking.</b> Se ordena por una medida, sin mezclar señales ni aprender pesos (<a href="../modules/m48-grafos-amigos.html#otras-senales">M48</a>). Tampoco hay embeddings del grafo ni GNN.</li>
<li><b>El examen es optimista.</b> Las aristas escondidas al azar no son amistades futuras.</li>
<li><b>Las proyecciones de GDS envejecen.</b> Una amistad nueva no entra hasta que se proyecta otra vez; <code>pymk cargar</code> las suelta, pero la API en marcha reutiliza la que exista.</li>
<li><b>No hay autenticación.</b> Cualquiera en tu máquina puede bloquear en nombre de otra persona.</li>
<li><b>Los amigos en común revelan.</b> Aun con los filtros, "3 amigos en común" permite deducir cosas de listas ajenas. El grafo de SNAP está anonimizado; uno real necesita revisar esto antes de publicar.</li>
<li><b>Redis no persiste los bloqueos.</b> El compose no le da volumen: al recrear el contenedor se pierden. En producción el bloqueo vive en la base principal.</li>
</ul>
''')
add('<h3 id="limitaciones-costo">Costo y latencia, con la cuenta a mano</h3>\n')
add(table(['Cuenta', 'Supuesto', 'Resultado'], [
    ['Segundo salto de una persona típica sintética', '20 amigos × 20 vecinos', '400 aristas'],
    ['Con un amigo famoso, sin tope', '19 × 20 + 4 000', '4 380 aristas'],
    ['Con tope 200', '19 × 20 + 200', '580 aristas'],
    ['PPR sintético por persona', '198 000 aristas × 2 sentidos × 20 iteraciones', 'hasta 7.9 millones de recorridos'],
    ['PPR para las 20 005 personas, una por una', '7.9 millones × 20 005', 'unos 158 mil millones de recorridos'],
]))
add('<p>Las tres primeras filas son por petición y caben en una API. La última dice por qué PPR no se calcula así para todos: en producción se precalcula por lotes con caminatas acotadas y se guardan las listas (<a href="../modules/m48-grafos-amigos.html#pipeline-pymk">M48, el pipeline</a>). El costo en dinero es cero: todo corre en tu máquina.</p>\n')
add('<h3 id="limitaciones-produccion">Qué cambia en producción</h3>\n')
add(figure(flow('fml06z', 'El mismo camino en producción', 'Cuatro cajas: eventos de amistad, cálculo por lotes de candidatos, almacén de listas y servicio que filtra en línea.',
                [('Eventos', 'outbox y cola'), ('Lotes', 'candidatos y ranking'), ('Listas', 'por persona'), ('En línea', 'filtros al leer')], 'queue'),
           '<b>Figura ML06.22.</b> Los candidatos se precalculan; los filtros se aplican al leer, para que un bloqueo valga al instante.'))

# ---------------------------------------------------------------- repositorio y conectar
add(repo_box('ml06', 'Sube el proyecto a un repositorio propio, por ejemplo <code>ml06-neo4j</code>, y pega aquí el enlace. Revisa con <code>git status</code> que <code>datos/</code> no aparezca.', [
    ('contenedores', 'Los dos contenedores están sanos y <code>gds.version()</code> responde.'),
    ('cargado', 'Cargaste los dos grafos y las cuentas coinciden con las del paso 2.'),
    ('medido', 'Tienes el recall@10 de los seis métodos con sus intervalos.'),
    ('redis', 'Sin tope, Neo4j y Redis devuelven las mismas listas, salvo empates.'),
    ('pruebas', '<code>uv run pytest</code> pasa las 22 pruebas.'),
    ('fallas', 'Provocaste las cuatro fallas y sabes qué las evita.'),
    ('informe', 'Llenaste las tablas del informe y elegiste el método de la API.'),
]))
add(connect([
    (f'<a href="{ML0}">ML00, el laboratorio</a> y <a href="{ML1}">ML01, la línea base</a>', 'De ahí vienen la idea de esconder para examinar, la línea base popular y los intervalos. Aquí el examen es sobre aristas y no sobre el futuro.'),
    (f'<a href="{ML2}">ML02, comprados juntos</a>', 'Su matriz ítem a ítem es un grafo de dos tipos de nodo. Puedes cargar las compras en Neo4j y comparar la coocurrencia con esta consulta de dos saltos.'),
    ('<a href="ml03-para-ti.html">ML03, para ti</a>', 'Sus factores son embeddings aprendidos de interacciones; aplicados a la matriz de amistades serían embeddings del grafo.'),
    (f'<a href="{ML4}">ML04, dos torres</a>', 'El segundo salto es un generador de candidatos como las dos torres. Las dos fuentes se pueden unir antes de ordenar.'),
]))
