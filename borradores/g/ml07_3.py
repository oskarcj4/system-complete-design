# ML07, parte 3: viaje, decisiones, cómo comprobar, limitaciones, repositorio y cómo conectar.

# ---------------------------------------------------------------- viaje
add('<h2 id="viaje">El viaje de un dato</h2>\n')
add('<p>Una decisión de LinUCB, desde que aparece la impresión hasta que sirve para juzgar otra política.</p>\n')
add(figure(seq('fml07q', 'El viaje de una decisión',
               'Tu terminal corre bandits registrar. registro.py crea LinUCB. En cada impresión, contextual.py sortea el contexto, pide las probabilidades a la política, '
               'sortea el brazo, pregunta el clic, escribe la línea en decisiones.jsonl y la política aprende. Después, bandits evaluar lee el archivo, lo valida, '
               'calcula el promedio ingenuo, IPS y el valor real, e imprime la tabla.',
               [('t', 'terminal'), ('r', 'registro.py'), ('c', 'contextual.py'), ('p', 'LinUCB'), ('d', 'datos/')],
               [('t', 'r', 'bandits registrar', 'req'), ('r', 'c', 'correr_contextual(anotar)', 'req'), ('c', 'c', 'contexto x y suerte', 'req'),
                ('c', 'p', 'propensiones(x)', 'req'), ('p', 'c', '[0.033, 0.933, 0.033]', 'res'), ('c', 'c', 'sortea brazo y clic', 'req'),
                ('c', 'r', 'anotar(t, x, brazo, p, clic)', 'req'), ('r', 'd', 'una línea JSON', 'req'), ('c', 'p', 'aprender(brazo, x, clic)', 'req'),
                ('cut', 'más tarde'),
                ('t', 'r', 'bandits evaluar', 'req'), ('r', 'd', 'lee y valida', 'req'), ('d', 'r', '50 000 filas', 'res'), ('r', 't', 'ingenuo, IPS, real', 'res')]),
              '<b>Figura ML07.36.</b> El viaje completo. La propensión se anota antes de que la política aprenda del clic.'))
add(table(['Paso', 'De → a', 'Qué viaja', 'Dónde queda'], [
    ['1', 'terminal → <code>registro.py</code>', '<code>n</code>, semilla y <code>epsilon</code>', 'en el proceso'],
    ['2', '<code>contextual.py</code> → sí mismo', 'el vector <code>x</code> y tres números de suerte', 'en memoria'],
    ['3', '<code>LinUCB</code> → <code>contextual.py</code>', 'tres probabilidades', 'en memoria'],
    ['4', '<code>contextual.py</code> → <code>registro.py</code>', 'la decisión con su propensión y el clic', '<code>datos/decisiones.jsonl</code>'],
    ['5', '<code>contextual.py</code> → <code>LinUCB</code>', 'brazo, <code>x</code> y clic', '<code>A⁻¹</code> y <code>b</code> del brazo, hasta que el proceso termina'],
    ['6', '<code>datos/</code> → <code>registro.py</code>', 'todas las filas', 'en memoria'],
    ['7', '<code>registro.py</code> → terminal', 'tres columnas por miniatura', 'en tu pantalla'],
]))

# ---------------------------------------------------------------- decisiones
add('<h2 id="decisiones">Decisiones guiadas</h2>\n')
add('<p>Ocho decisiones de diseño de esta guía, cada una con su explicación y el enlace a la sección que la desarrolla.</p>\n')
F(37, 'fml0737', 'El orden de las decisiones', 'Las ocho decisiones siguen el recorrido: el mundo y las líneas base, la comparación, las políticas, el tiempo y el registro.',
  [('Mundo', 'y líneas base'), ('Comparar', 'misma suerte'), ('Explorar', 'y olvidar'), ('Registrar', 'para después')], 'Las ocho decisiones, en cuatro grupos.', 'client')
add(predict('ml07-bandits'))

# ---------------------------------------------------------------- comprueba
add('<h2 id="comprueba">Cómo comprobar que funciona</h2>\n')
add('<h3 id="comprueba-pruebas">Las pruebas, con ejemplos resueltos a mano</h3>\n')
add(step_map('tests', 'El código de los nueve pasos.', 'Veinticinco pruebas en verde.', 'Cada cuenta de Antes de empezar queda fijada en una prueba.', '<a href="#ae-ucb">UCB1</a> y <a href="#ae-propension">la propensión</a>', 'unos 30 min'))
add('<p>Ninguna prueba espera que una política «gane»: eso depende del azar y se mide con semillas. Las pruebas fijan lo que sí es determinista: fórmulas, momentos, formas y errores. Ninguna lee <code>datos/</code>.</p>\n')
F(38, 'fml0738', 'Qué fija cada archivo de pruebas', 'Cinco archivos: políticas, simulación, contextual, registro y bucle.',
  [('politicas', 'fórmulas'), ('simular', 'tiempo y semilla'), ('contextual', 'álgebra'), ('registro', 'IPS y log'), ('bucle', 'Gini y examen')], 'Las pruebas miran cuentas, no resultados de una carrera.')


def T(path, que, entra, pseudo, plan):
    add(W(path, que, '<code>uv run pytest</code>.', entra, 'Verde o rojo.', 'tests', pseudo, plan))


T('tests/test_politicas.py', 'Fija las fórmulas de las políticas.', 'Conteos puestos a mano.',
  ['Cargar conteos y comprobar el bono, las propensiones y la elección.', 'Comprobar el descuento y el nombre inválido.'],
  [('import numpy', [('def cargar', 'Escribe el estado directamente: la prueba no depende del azar.'),
                     ('assert bono[0]', 'La cuenta de la figura ML07.9.')]),
   ('def test_propensiones', [('assert p.propensiones', 'El 0.9333 de la figura ML07.8.'),
                              ('assert p.elegir(None) == 0 ', 'Con una sola prueba, el brazo 0 sigue en calentamiento.'),
                              ('assert q ==', 'Un brazo que gana siempre: 1001/1002.')]),
   ('def test_el_descuento', [('assert p.n.tolist', 'El primer conteo se achicó a la mitad antes de la segunda vista.'),
                              ('pytest.raises', 'El error es claro.')])])
T('tests/test_simular.py', 'Fija el entorno, la repetibilidad y los tres modos de retraso.', 'Entornos chicos.',
  ['Arrepentimiento y cambio de CTR con CTR de 0 y 1.', 'Dos corridas iguales.', 'Los tres momentos de la figura ML07.14.'],
  [('from collections', [('assert e.arrepentimiento(0, 0)', 'La cuenta a mano.'),
                         ('cambio=(2', 'Con CTR 0 y 1 el clic no depende de la suerte.')]),
   ('def test_misma_semilla', [('assert a.jugadas.tolist', 'Misma semilla, mismas decisiones.'),
                               ('np.diff(curva)', 'El arrepentimiento nunca baja.')]),
   ('@pytest.mark', [('("esperar"', 'El modo y lo que tiene que quedar en la cola.'),
                     ('class UnoSiempre', 'Un azar de juguete: el clic tarda 1.'),
                     ('def test_modo_desconocido', 'El error de un modo mal escrito.')])])
T('tests/test_contextual.py', 'Fija el mundo con contexto y el álgebra de LinUCB.', 'Vectores a mano.',
  ['Comprobar el CTR de dos contextos.', 'Un paso de LinUCB.', 'La inversa contra <code>numpy.linalg.inv</code> y el piso.'],
  [('import numpy', [('assert drama', 'La fila «ni acción ni teléfono».'),
                     ('assert int(np.argmax(drama))', 'La mejor cambia con el contexto.')]),
   ('def test_un_paso', [('p = LinUCB(brazos=1, d=2', 'Antes de aprender: 1.'),
                         ('def test_sherman', 'La inversa incremental es la inversa.'),
                         ('assert p.inversa[0]', 'Comparada con la calculada de cero.')]),
   ('def test_el_piso', [('assert q.min()', '0.2 entre 4 brazos.')])])
T('tests/test_registro.py', 'Fija IPS, la validación y el formato del log.', 'Cuatro filas a mano y una corrida de 20.',
  ['IPS e ingenuo sobre cuatro filas.', 'Los dos errores de validación.', 'Escribir 20 filas y leerlas.'],
  [('import pytest', [('LOG =', 'El log de la figura ML07.18.'),
                      ('assert registro.ips(LOG, 0)', 'La cuenta a mano.')]),
   ('def test_validar', [('rota =', 'Sin la columna.'),
                         ('tmp_path / "log.jsonl"', 'Una carpeta temporal de pytest.'),
                         ('assert f["propension"] in', 'Solo dos valores posibles con <code>epsilon</code> 0.3.')])])
T('tests/test_bucle.py', 'Fija el examen, Gini y el tamaño de la lista.', 'Listas chicas y 100 sesiones.',
  ['Probabilidades de examen y los dos extremos de Gini.', 'Cinco impresiones por sesión y ningún ítem dos veces.'],
  [('import pytest', [('assert examen(3)', '1, 1/log2(3) y 1/log2(4).')]),
   ('def test_cada_sesion', [('assert r.impresiones.sum()', '100 sesiones por 5 lugares.'),
                             ('assert r.impresiones.max()', 'Nadie aparece dos veces en una lista.')])])
add(try_('uv run pytest -q', 'La última línea dice <code>25 passed</code>. Si una falla, el mensaje muestra los dos valores comparados.'))

add('<h3 id="comprueba-fallas">Las fallas, a propósito</h3>\n')
add('<p>Cuatro maneras de equivocarse sin que nada dé error. El script las provoca todas.</p>\n')
add(W('fallas.py', 'Provoca las cuatro fallas, una por argumento.', 'Tú.', 'El nombre de la falla.', 'Números para comparar.', 'fallas',
      ['Tardía: Thompson con los tres modos y sin retraso.', 'Cambio: con y sin descuento.', 'Semilla: contar en cuántas gana cada una.', 'Propensión: evaluar con la registrada y con una supuesta.'],
      [('"""', [('for modo in', 'Diez semillas por modo, con clics que tardan hasta 2 000 impresiones.'),
                ('r = varias.muchas("thompson", range(10)).fila()', 'La referencia sin retraso.')]),
       ('def cambio', [('nuevo =', 'En la impresión 10 000, la miniatura 1 sube a 9&#8239;%.'),
                       ('for nombre, descuento', 'La misma política, olvidando o no.')]),
       ('def semilla', [('gana =', 'Semillas donde epsilon perdió menos.'),
                        ('media, bajo, alto', 'La respuesta con su incertidumbre.')]),
       ('def propension', [('frecuencia =', 'Lo que se supondría sin la columna: cuánto salió cada brazo en total.'),
                           ('supuestas =', 'El mismo log con esa suposición.'),
                           ('sin = [', 'La validación rechaza un log sin la columna.')]),
       ('ESCENARIOS =', [('sys.exit', 'Sin argumento válido, explica el uso.')])]))

F(39, 'fml0739', 'Falla 1: la recompensa tardía', 'Con retraso, la política decide muchas veces antes de saber qué pasó con las impresiones anteriores.',
  [('t = 0', 'decide a ciegas'), ('1 a 2 000', 'llegan clics'), ('t = 2 000', 'cierra la primera'), ('después', 'siempre atrasado')], 'Las primeras 2 000 impresiones se deciden casi sin datos.', 'cache')
add(fail(1, 'clics que llegan tarde', '<code>uv run python fallas.py tardia</code>.',
         'Cuatro líneas. <code>sin retraso</code> es la referencia; <code>esperar</code> no debería mejorarla, porque decide con menos información.',
         'En una tienda, la compra llega horas después. Contabilizarla mal sesga los estimados justo en los ítems recién mostrados, y nada falla a la vista.',
         'Compara las tres contra la referencia y anota las diferencias, que pueden ser chicas.', before='Predice qué modo infla los estimados.'))
F(40, 'fml0740', 'Falla 2: el CTR cambia', 'Durante 10 000 impresiones gana la miniatura 3; después la miniatura 1 sube a 9 por ciento, y los conteos viejos tardan en reflejarlo.',
  [('0 a 10 000', 'gana la 3'), ('cambio', '1 pasa a 9%'), ('sin descuento', 'sigue en la 3'), ('con descuento', 'vuelve a mirar')], 'Lo que se espera ver.', 'cache')
add(fail(2, 'un CTR que cambia', '<code>uv run python fallas.py cambio</code>.',
         'Dos líneas. La parte que fue al brazo que termina mejor tiene que ser mayor con descuento.',
         'Las modas, las temporadas y los precios cambian el CTR. Una política que dejó de explorar no se entera.',
         'El descuento tiene un precio: con un mundo estable, debería perder más que sin él. Compruébalo llamando a <code>varias.muchas</code> con y sin <code>descuento</code>, sin el argumento <code>cambio</code>.'))
F(41, 'fml0741', 'Falla 3: una sola semilla', 'Con una semilla se declara un ganador; con 30 se ve que el ganador cambia.',
  [('semilla 0', 'gana A'), ('semilla 1', 'gana B'), ('30 semillas', 'cuántas cada una'), ('intervalo', '¿cruza 0?')], 'El orden de las dos primeras cajas es un ejemplo.')
add(fail(3, 'concluir con una semilla', '<code>uv run python fallas.py semilla</code>, y antes dos o tres corridas de <code>bandits una</code> con <code>--n 3000</code> y distintas <code>--semilla</code>.',
         'El script dice en cuántas de 30 semillas gana cada política. Si no es 30 a 0, existe una semilla que «demuestra» lo contrario.',
         'Así se aprueban cambios que no mejoran nada: una prueba corta que salió bien.',
         'Mira si el intervalo de la diferencia cruza el 0 antes de elegir.'))
F(42, 'fml0742', 'Falla 4: la propensión supuesta', 'LinUCB muestra cada miniatura más a quienes la prefieren. Sin la propensión por fila, suponer la frecuencia global devuelve el promedio ingenuo.',
  [('LinUCB', 'elige por contexto'), ('sin columna', 'se supone n_a / N'), ('IPS', '= promedio ingenuo'), ('resultado', 'sesgado')], 'La cuenta: sum(clic / (n_a / N)) / N = sum(clic) / n_a.', 'db')
add(fail(4, 'evaluar sin la propensión registrada', '<code>uv run python fallas.py propension</code>.',
         'La columna <code>registrada</code> queda cerca de <code>real</code>; la <code>supuesta</code> es el promedio ingenuo y se aleja, sobre todo en las miniaturas que LinUCB elige según el contexto. Al final sale <code>fila 0: faltan propension</code>.',
         'Con la suposición crees que una miniatura rinde más de lo que rinde, porque solo se mostró donde le iba bien. El número no avisa.',
         'No hay arreglo posterior: hay que registrar la columna desde el primer día.'))

# ---------------------------------------------------------------- limitaciones
add('<h2 id="limitaciones">Limitaciones</h2>\n')
add('<ul>\n<li><b>El mundo es inventado.</b> Los clics son independientes, el CTR no depende de lo visto antes y no hay personas que se cansen.</li>\n'
    '<li><b>Tres brazos.</b> Con los cien videos de la excusa, las pruebas iniciales cuestan mucho más; suele explorarse sobre pocos candidatos ya filtrados.</li>\n'
    '<li><b>Una decisión por impresión.</b> No hay listas, salvo en el bucle. Los bandits de listas quedan fuera.</li>\n'
    '<li><b>IPS y nada más.</b> Con propensiones chicas la varianza es enorme; SNIPS y el recorte de pesos la reducen y son tema de ML08 (planeada).</li>\n'
    '<li><b>Riesgo que queda:</b> un bandit optimiza el clic. Lo que hace clic no siempre es lo que conviene mostrar.</li>\n</ul>\n')
F(43, 'fml0743', 'Lo que el simulador no tiene', 'Fatiga, dependencia entre impresiones, listas y objetivos distintos del clic quedan fuera.',
  [('Fatiga', 'no está'), ('Listas', 'solo en el bucle'), ('Muchos brazos', 'no está'), ('Valor real', 'solo clic')], 'Cuatro cosas que un sistema real tiene.', 'gpu')

add('<h3 id="limitaciones-costo">Costo y latencia, con la cuenta a mano</h3>\n')
add(table(['Qué', 'Cuenta', 'Resultado'], [
    ['<code>comparar</code>', '5 políticas × 30 semillas × 10 000', '1 500 000 decisiones'],
    ['<code>contextual</code>', '3 políticas × 10 semillas × 10 000', '300 000 decisiones'],
    ['<code>bucle</code>', '3 modos × 30 días × 1 000 sesiones', '90 000 sesiones'],
    ['Propensión de Thompson', '1 000 sorteos × 3 brazos', '3 000 números por decisión anotada'],
    ['El log', '50 000 filas × 140 bytes (supuesto)', 'unos 7 MB'],
]))
add('<p>No hay costo por API: todo es CPU en tu máquina. El tiempo de cada comando depende de ella; anótalo tú.</p>\n')
F(44, 'fml0744', 'Dónde se va el tiempo', 'El bucle de Python repite una decisión por impresión; numpy hace las cuentas de cada una.',
  [('comparar', '1.5 M vueltas'), ('cada vuelta', 'elegir y aprender'), ('Python', 'una a la vez'), ('producción', 'en lotes')], 'El costo es el número de vueltas.', 'client')
add('<h3 id="limitaciones-produccion">Qué cambia en producción</h3>\n')
add(table(['Aquí', 'En producción'], [
    ['La política aprende en cada impresión.', 'Se actualiza por lotes (cada minuto u hora) y muchas réplicas deciden con el mismo estado.'],
    ['El clic llega al instante.', 'Se une por id de impresión, con ventana y sucesos duplicados (<a href="%s#log">M43</a>).' % M43],
    ['Un archivo JSONL.', 'Un flujo de eventos y una tabla particionada por día, con la versión de la política en cada fila.'],
    ['La propensión de la política.', 'La de la lista final: filtros y reglas posteriores la cambian, y hay que registrar la que de verdad se aplicó.'],
    ['El CTR real se conoce.', 'Nunca. Se estima con experimentos en línea y con evaluación contrafactual.'],
]))
F(45, 'fml0745', 'El mismo ciclo, repartido', 'En producción las réplicas deciden con un estado compartido, los eventos van a un flujo, un trabajo los une y actualiza el estado.',
  [('Réplicas', 'deciden'), ('Eventos', 'con propensión'), ('Unir', 'con ventana'), ('Actualizar', 'por lotes')], 'Lo que hoy es un bucle en un proceso, separado.')

# ---------------------------------------------------------------- repositorio
add(repo_box('ml07', 'Sube el proyecto a un repositorio propio, por ejemplo <code>ml07-bandits</code>, y pega aquí el enlace. Revisa con <code>git status</code> que <code>datos/</code> no aparezca.', [
    ('entorno', '<code>uv sync</code> instaló numpy 2.5.5 y pytest 9.2.0.'),
    ('politicas', '<code>bandits una</code> funciona con las cinco políticas.'),
    ('comparar', '<code>bandits comparar</code> escribió el CSV y sabes qué intervalos cruzan el 0.'),
    ('contextual', 'Anotaste el arrepentimiento de Thompson sin contexto y de LinUCB.'),
    ('log', '<code>bandits evaluar</code> mostró las tres columnas y sabes cuál se acerca a la real.'),
    ('bucle', 'Anotaste el Gini de los tres modos.'),
    ('pruebas', '<code>uv run pytest</code> dice <code>25 passed</code>.'),
    ('fallas', 'Provocaste las cuatro fallas y viste su síntoma.'),
]))

# ---------------------------------------------------------------- conectar
add(connect([
    ('ML00, el laboratorio', f'La costumbre de medir con semilla fija y de comparar contra un piso. Aquí el piso es el azar. <a href="{ML0}">ML00</a>.'),
    ('ML01, la línea base', f'Lo popular es la política codiciosa de un catálogo entero. La diferencia pareada viene de ahí. <a href="{ML1}">ML01</a>.'),
    ('ML02 y ML03', f'Sus listas solo aprenden de lo que ya se mostró; explorar es lo que les da datos de ítems nuevos. <a href="{ML2}">ML02</a> y <a href="{ML3}">ML03</a>.'),
    ('ML04, dos torres', f'Sus candidatos son un buen conjunto de brazos: explorar entre 100 es posible, entre millones no. <a href="{ML4}">ML04</a>.'),
    ('M47, re-ranking y exploración', f'La teoría de <a href="{M47}#exploracion-politicas">las políticas</a>, <a href="{M47}#contextual">el bandit contextual</a> y <a href="{M47}#bucle">el bucle</a>, y el término <a href="../glosario.html#t-bandit">bandit</a> en el glosario.'),
]))
