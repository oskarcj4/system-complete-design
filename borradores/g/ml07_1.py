# ML07, parte 1: objetivos, la excusa con la arquitectura, el viaje corto y Antes de empezar.

add(objectives([
    'Construir un simulador de clics con un CTR que solo él conoce, y medir cada política por su arrepentimiento: los clics que pierde por no saber la respuesta.',
    'Programar azar y codicioso como líneas base, y después epsilon-greedy, UCB1 y Thompson.',
    'Comparar con 30 semillas y con la diferencia pareada, en lugar de creerle a una sola corrida.',
    'Agregar contexto con un bandit lineal (LinUCB) y registrar cada decisión con su propensión para poder evaluarla después.',
    'Romper el sistema a propósito: clics que llegan tarde, un CTR que cambia, una sola semilla, un log sin propensión y un bucle de retroalimentación.',
]))

# ---------------------------------------------------------------- la excusa
add('<h2 id="excusa">La excusa</h2>\n')
add(f'<p>Cien videos nuevos entran hoy. Nadie los vio, así que no tienen CTR (la proporción de impresiones que reciben un clic), y las impresiones para probarlos son pocas. Las guías anteriores aprendían de clics que ya existían. Aquí el sistema decide <b>qué clics va a conocer</b>: cada ítem que muestra es un dato más, y cada ítem que no muestra sigue siendo un misterio. Ese problema se llama <dfn data-term="bandit">bandit</dfn>, y M47 lo explica en <a href="{M47}#exploracion">explorar o explotar</a>.</p>\n')
add('<p>El ejemplo de toda la guía es el de M47: un video con tres miniaturas, con CTR de 4&#8239;%, 5&#8239;% y 6.5&#8239;%, y 10 000 impresiones para repartir. Los tres números solo los conoce el simulador. Con un mundo inventado puedes hacer algo imposible en producción: saber cuál era la respuesta correcta y contar cuánto perdió cada forma de decidir.</p>\n')
add('<p>No hay API, base de datos ni contenedores. Todo es un paquete de Python con numpy que corres desde la terminal, y una carpeta <code>datos/</code> con los resultados. Meter un servidor aquí no enseñaría nada sobre explorar.</p>\n')


def arch():
    f = 'fml071'
    b = []
    b.append('<rect class="dg-frame" x="8" y="8" width="756" height="420" rx="8"/>')
    b.append(text(20, 420, 'tu máquina', 'dg-group'))
    b.append(box(24, 60, 140, 46, 'tu terminal', 'uv run …', 'client', 'terminal'))
    for part, y, lab, sub, cls in [('fallas', 200, 'fallas.py', 'cuatro fallas', 'dg-warnbox'), ('tests', 270, 'tests/', 'pytest', 'dg-box')]:
        b.append(f'<g data-part="{part}"><rect class="{cls}" x="24" y="{y}" width="140" height="46" rx="6"/>'
                 + text(94, y + 20, lab, 'dg-label', 'middle') + text(94, y + 36, sub, 'dg-tiny', 'middle') + '</g>')
    b.append('<rect class="dg-frame" x="200" y="28" width="388" height="368" rx="8"/>')
    b.append(text(212, 46, 'paquete bandits', 'dg-group'))
    b.append(box(212, 58, 174, 46, 'cli.py', 'seis comandos', 'service', 'cli'))
    b.append(box(402, 58, 174, 46, 'config.py', 'los números', 'service', 'config'))
    b.append(box(212, 134, 174, 46, 'simular.py', 'el bucle', 'service', 'simular'))
    b.append(box(402, 134, 174, 46, 'entorno.py', 'CTR oculto', 'gpu', 'entorno'))
    b.append(box(402, 196, 174, 46, 'politicas.py', 'cinco políticas', 'cache', 'politicas'))
    b.append(box(212, 196, 174, 46, 'varias.py', '30 semillas', 'service', 'varias'))
    b.append(box(212, 268, 174, 46, 'contextual.py', 'LinUCB', 'cache', 'contextual'))
    b.append(box(402, 268, 174, 46, 'registro.py', 'log e IPS', 'service', 'registro'))
    b.append(box(212, 340, 174, 46, 'bucle.py', '20 ítems, 30 días', 'service', 'bucle'))
    b.append('<rect class="dg-frame" x="616" y="134" width="138" height="180" rx="8"/>')
    b.append(text(628, 152, 'datos/', 'dg-group'))
    for part, y, lab in [('csv', 184, 'comparacion.csv'), ('log', 270, 'decisiones.jsonl')]:
        b.append(f'<g data-part="{part}">' + rect(624, y, 122, 30, layer='db') + text(685, y + 19, lab, 'dg-tiny', 'middle') + '</g>')
    b.append(edge(f, 'M164 81 H210'))
    b.append(edge(f, 'M299 104 V132'))
    b.append(edge(f, 'M386 157 H400'))
    b.append(edge(f, 'M350 180 L420 196'))
    b.append(edge(f, 'M576 219 H600 V199 H622'))
    b.append(edge(f, 'M576 291 H622'))
    b.append(edge(f, 'M164 223 H198'))
    b.append(edge(f, 'M164 293 H198'))
    for n, x, y in [(1, 186, 68), (2, 318, 118), (3, 393, 144), (4, 385, 188), (5, 600, 210), (6, 600, 306), (7, 182, 212), (8, 182, 282)]:
        b.append(pin(n, x, y))
    desc = ('Todo corre en tu máquina. A la izquierda, tu terminal, fallas.py y las pruebas. En el centro, el paquete bandits: cli, config, simular, '
            'entorno, politicas, varias, contextual, registro y bucle. A la derecha, la carpeta datos con comparacion.csv y decisiones.jsonl. '
            'Ocho flechas numeradas: el comando, la orden de simular, la consulta del clic, la decisión de la política, la tabla de resultados, '
            'el log de decisiones, las fallas y las pruebas.')
    return svg(f, 770, 436, 'El laboratorio de bandits: qué corre dónde', desc, '\n'.join(b))


add(figure(arch(), '<b>Figura ML07.1.</b> Todo lo que vas a armar. Nada sale de tu máquina: el único tráfico hacia afuera es la instalación de numpy y pytest.', arch=True))
add('<p>Cada flecha numerada es una conversación entre dos piezas:</p>\n')
add(table(['#', 'De → a', 'Protocolo y formato', 'Ejemplo', 'Con qué permiso'], [
    ['1', 'terminal → <code>cli.py</code>', 'un proceso nuevo; los argumentos llegan como texto', '<code>uv run bandits una thompson</code>', 'tu usuario del sistema'],
    ['2', '<code>cli.py</code> → <code>simular.py</code>', 'una llamada de función', '<code>correr(politica, entorno, semilla=0)</code>', 'ninguno: es el mismo proceso'],
    ['3', '<code>simular.py</code> → <code>entorno.py</code>', 'llamada: impresión y brazo; vuelve 0 o 1', '<code>entorno.clic(17, 2)</code>', 'el CTR no sale del entorno hacia la política'],
    ['4', '<code>simular.py</code> → <code>politicas.py</code>', 'llamada: elegir, ver y clic', '<code>politica.elegir(rng)</code>', 'la política solo ve sus conteos'],
    ['5', '<code>varias.py</code> → <code>datos/</code>', 'un archivo CSV', '<code>thompson,…,al_mejor</code>', 'tu usuario, dentro del proyecto'],
    ['6', '<code>registro.py</code> → <code>datos/</code>', 'JSON Lines: un objeto por decisión', '<code>{"brazo": 1, "propension": 0.93, "clic": 0}</code>', 'tu usuario, dentro del proyecto'],
    ['7', '<code>fallas.py</code> → el paquete', '<code>import</code>', '<code>varias.muchas("thompson", …)</code>', 'tu usuario'],
    ['8', '<code>tests/</code> → el paquete', '<code>import</code> en el mismo proceso', '<code>registro.ips(LOG, 0)</code>', 'ninguno: no leen <code>datos/</code> salvo una carpeta temporal'],
]))
add('<p>La frontera es tu máquina. No se abre ningún puerto, no hay credenciales y no hay datos de personas: todas las impresiones y los clics son inventados. Lo único que cruza la frontera es la descarga de dos bibliotecas desde PyPI, hacia adentro, una vez.</p>\n')

add('<h3 id="excusa-viaje">El viaje, por adelantado</h3>\n')
add('<p>Una impresión, de principio a fin. Todo el proyecto es repetir esto miles de veces y sumar. La versión completa está en <a href="#viaje">El viaje de un dato</a>.</p>\n')
add(figure(flow('fml07v0', 'Una impresión en cuatro pasos',
                'La política elige una miniatura con lo que sabe; el entorno decide si hay clic según el CTR oculto; la política actualiza sus conteos; '
                'el simulador suma lo que se perdió por no jugar la mejor.',
                [('Elegir', 'con sus conteos'), ('Clic o no', 'CTR oculto'), ('Aprender', 'ver y clic'), ('Sumar', 'lo perdido')]),
              '<b>Figura ML07.2.</b> El bucle que se repite 10 000 veces por corrida.'))

# ---------------------------------------------------------------- antes de empezar
add('<h2 id="antes">Antes de empezar</h2>\n')
add('<h3 id="ae-repaso">Lo que viene de las guías anteriores</h3>\n')
add('<p>Esta guía funciona sola y no usa MovieLens ni el laboratorio de ML00: su mundo es simulado. Aun así, cinco ideas de las guías anteriores vuelven.</p>\n')
add(figure(cards('fml07r', 'Lo que vuelve de ML00 a ML04', 'Cinco tarjetas: la línea base, la semilla fija, los intervalos con diferencia pareada, el arranque en frío y el bucle de aprender de lo que uno mismo mostró.', [
    ('La línea base', 'Nada se celebra sin ganarle a lo simple (ML01).', 'Aquí la línea base son dos: azar y codicioso.'),
    ('La semilla fija', 'Dos corridas con la misma semilla dan lo mismo (ML00).', 'Además, todas las políticas enfrentan la misma suerte.'),
    ('La diferencia pareada', 'Comparar persona por persona da un intervalo angosto (ML01).', 'Ahora se compara semilla por semilla.'),
    ('Arranque en frío', 'Un ítem sin historia no tiene vector (ML03 y ML04).', 'Explorar es la forma de conseguirle esa historia.'),
    ('Índice que aprende de sí', 'El modelo se entrena con lo que el sistema mostró (ML02 a ML04).', 'El último paso mide qué le pasa al catálogo por eso.'),
], layer='client'), '<b>Figura ML07.R.</b> Lo que vuelve, y dónde.'))
add(table(['Idea', 'Dónde se explica', 'Dónde la usas aquí'], [
    ['La línea base', f'<a href="{ML1}#ae-popular">ML01, Cuatro maneras de contar lo popular</a>', '<a href="#paso-politicas">Paso 3</a>'],
    ['La semilla', f'<a href="{ML0}#ae-particion">ML00, El pasado entrena y el futuro examina</a>', '<a href="#paso-entorno">Paso 2</a>'],
    ['La diferencia pareada', f'<a href="{ML1}#ae-pareada">ML01, la diferencia pareada</a>', '<a href="#paso-semillas">Paso 6</a>'],
    ['El arranque en frío', f'<a href="{ML3}#comprueba-fallas">ML03, la falla 3</a>', '<a href="#ae-explorar">Explorar o explotar</a>'],
    ['Aprender de lo mostrado', f'<a href="{M47}#bucle">M47, el bucle de retroalimentación</a>', '<a href="#paso-bucle">Paso 9</a>'],
]))

add('<h3 id="ae-instalar">Qué tienes que tener instalado</h3>\n')
add(table(['Herramienta', 'Para qué', 'Cómo comprobarlo'], [
    ['Git Bash, solo en Windows', 'Los comandos de la guía son de bash.', '<code>bash --version</code>'],
    ['uv', 'Instala Python 3.13, numpy y pytest.', '<code>uv --version</code>'],
]))
add(f'<p>Nada más: ni Docker, ni Ollama, ni GPU, ni claves de API. Cómo se instalan la terminal y uv está en <a href="{ML0}#ae-terminal">Antes de empezar de ML00</a>. Crea la carpeta del proyecto y entra:</p>\n')
add(code('bash', 'mkdir ml07-bandits\ncd ml07-bandits'))

add('<h3 id="ae-lamina">Los términos de la guía</h3>\n')
TERMS = [('Brazo', 'una opción a mostrar'), ('Recompensa', 'clic: 0 o 1'), ('Arrepentimiento', 'clics perdidos'),
         ('Explorar', 'probar lo dudoso'), ('Epsilon-greedy', '10% al azar'), ('UCB1', 'estimado + bono'),
         ('Thompson', 'sortear y elegir'), ('Semilla', 'el azar repetible'), ('Contexto', 'quién mira'),
         ('Propensión', 'probabilidad de elegir'), ('IPS', 'pesar 1 / p'), ('Bucle', 'mostrar y aprender')]
add(figure(plate('fml07l', 'Lámina ML07.A: los términos de explorar',
                 'Doce términos en una rejilla: brazo, recompensa, arrepentimiento, explorar, epsilon-greedy, UCB1, Thompson, semilla, contexto, propensión, IPS y bucle de retroalimentación.',
                 TERMS, layer='cache'), '<b>Lámina ML07.A.</b> Los doce términos.'))
add(plate_key([
    ('Brazo', 'Cada opción que se puede mostrar: aquí, una miniatura. El nombre viene de las palancas de las máquinas tragamonedas.', 'ae-simulador', 'El mundo simulado'),
    ('Recompensa', 'Lo que se observa después de elegir: 1 si hubo clic, 0 si no.', 'ae-simulador', 'El mundo simulado'),
    ('Arrepentimiento', 'Los clics esperados que se pierden por no jugar siempre el mejor brazo.', 'ae-arrepentimiento', 'El arrepentimiento'),
    ('Explorar', 'Mostrar algo de lo que se sabe poco, a costa de clics ahora.', 'ae-explorar', 'Explorar o explotar'),
    ('Epsilon-greedy', 'Casi siempre el que va ganando; una de cada diez, al azar.', 'ae-epsilon', 'Epsilon-greedy'),
    ('UCB1', 'El estimado más un bono que es grande cuando el brazo se probó poco.', 'ae-ucb', 'UCB1'),
    ('Thompson', 'Sortear un CTR posible por brazo y mostrar el del sorteo más alto.', 'ae-thompson', 'Thompson'),
    ('Semilla', 'El número que hace repetible el azar.', 'ae-semillas', 'Varias semillas'),
    ('Contexto', 'Lo que se sabe de la impresión antes de decidir.', 'ae-contextual', 'El contexto'),
    ('Propensión', 'La probabilidad que tenía la acción elegida cuando se eligió.', 'ae-propension', 'La propensión'),
    ('IPS', 'Estimar otra política pesando cada acierto por 1 dividido por la propensión.', 'ae-propension', 'La propensión'),
    ('Bucle', 'El sistema aprende de clics que él mismo provocó.', 'ae-bucle', 'El bucle'),
]))

# ---- simulador
add('<h3 id="ae-simulador">Un mundo donde sabes la respuesta</h3>\n')
add(analogy('Un examen de práctica con el solucionario guardado en un sobre. Quien responde no lo ve; quien corrige, sí.'))
add('<p>El simulador guarda un CTR real por brazo. Cuando le preguntan por una impresión, saca un número al azar entre 0 y 1: si es menor que el CTR, hay clic. La política que decide solo ve los ceros y unos.</p>\n')
b = [rect(20, 20, 210, 150, layer='cache'), t(125, 44, 'la política', 'dg-group', 'middle'),
     t(32, 74, 've: impresiones y clics'), t(32, 94, 'no ve: el CTR real'),
     rect(540, 20, 210, 150, layer='gpu'), t(645, 44, 'el entorno', 'dg-group', 'middle')]
for i, (n, c) in enumerate([('miniatura 1', '0.040'), ('miniatura 2', '0.050'), ('miniatura 3', '0.065')]):
    b += [t(556, 74 + 22 * i, n, 'dg-small'), t(734, 74 + 22 * i, c, 'dg-small dg-mono', 'end')]
b += [t(556, 152, 'clic si suerte < CTR'), edge('fml073', 'M232 70 H536'), t(384, 62, 'brazo 2', 'dg-small', 'middle'),
      edge('fml073', 'M536 130 H234', dashed=True), t(384, 122, '0 o 1', 'dg-small', 'middle')]
fig(3, 'fml073', 'Quién sabe qué', 'La política manda el número de un brazo y recibe 0 o 1. El entorno guarda el CTR real de las tres miniaturas, 0.040, 0.050 y 0.065, y la política nunca lo lee.', 190, b,
    'La separación que hace posible medir: la política no puede hacer trampa.')
add(f'<p>Hay un detalle que importa para comparar. El simulador sortea <b>toda</b> la suerte al construirse: un número por impresión y por brazo. Así, con la misma semilla, dos políticas que muestran la miniatura 2 en la impresión 17 reciben la misma respuesta. Se llaman <b>números aleatorios comunes</b> {REF}: la diferencia entre políticas deja de incluir la diferencia de suerte.</p>\n')
b = [t(20, 26, 'la tabla de suerte, sorteada antes de empezar (valores de ejemplo)', 'dg-group')]
head = ['impresión', 'miniatura 1', 'miniatura 2', 'miniatura 3']
rows = [['16', '0.412', '0.031', '0.770'], ['17', '0.905', '0.048', '0.012'], ['18', '0.233', '0.660', '0.519']]
for j, h in enumerate(head):
    b.append(t(90 + 130 * j, 56, h, 'dg-small', 'middle'))
for i, r in enumerate(rows):
    for j, v in enumerate(r):
        cls = 'dg-ok' if (i, j) == (1, 2) else 'dg-box'
        b += [rect(30 + 130 * j, 68 + 36 * i, 120, 30, cls, rx=6), t(90 + 130 * j, 88 + 36 * i, v, 'dg-small dg-mono', 'middle')]
b += [t(560, 100, 'thompson en la 17: miniatura 2', 'dg-small'), t(560, 118, '0.048 < 0.050: clic'),
      t(560, 146, 'epsilon en la 17: miniatura 2', 'dg-small'), t(560, 164, 'el mismo número: clic')]
fig(4, 'fml074', 'Números aleatorios comunes', 'Una tabla con una fila por impresión y una columna por miniatura. En la fila 17, columna miniatura 2, hay 0.048: como es menor que 0.050, cualquier política que la elija ahí recibe un clic.', 186, b,
    'Los valores de la tabla son de ejemplo; los tuyos salen del generador de numpy.')

# ---- explorar
add('<h3 id="ae-explorar">Explorar o explotar</h3>\n')
add(analogy('Tu restaurante de siempre contra el que abrió ayer. Ir siempre al de siempre te asegura una buena cena y te impide saber si el nuevo es mejor.'))
add(f'<p>El dilema entre <dfn data-term="explorar-explotar">explorar y explotar</dfn> es este. Explotar es mostrar lo que hoy parece mejor. Explorar es mostrar algo dudoso para saber más. La política más tentadora, la <b>codiciosa</b>, prueba un poco y después solo explota. Si en la prueba la miniatura buena tuvo mala suerte, no vuelve a aparecer. M47 lo cuenta en <a href="{M47}#exploracion">explorar o explotar</a>.</p>\n')
add(figure(compare('fml075', 'La trampa del codicioso',
                   'Con 20 pruebas por brazo y un CTR de 6.5 por ciento, la probabilidad de que la mejor miniatura no reciba ningún clic es 0.935 elevado a 20, cerca de 0.26. El codicioso puede descartarla para siempre; una política que sigue explorando vuelve a probarla.',
                   ['Prueba 20 veces cada una.', 'La 3 (6.5%) no saca clics:', '0.935^20 = 0.26 de las veces.', 'La 2 saca uno y gana.', 'La 3 no vuelve nunca.'],
                   ['Muestra más la que gana.', 'De vez en cuando, otra.', 'La 3 vuelve a salir.', 'Su estimado se corrige.', 'Cuesta algunos clics hoy.'],
                   'Codicioso', 'Con exploración'), '<b>Figura ML07.5.</b> El 0.26 es una cuenta: cada una de las 20 pruebas falla con probabilidad 1 − 0.065.'))

# ---- arrepentimiento
add('<h3 id="ae-arrepentimiento">El arrepentimiento: la vara de la guía</h3>\n')
add(analogy('El taxímetro de las malas decisiones: cada vez que tomas la ruta larga suma los minutos de más, aunque ese día el semáforo te haya favorecido.'))
add('<p>Contar clics no alcanza, porque dependen de la suerte. El <b>arrepentimiento</b> (en inglés, <i>regret</i>) suma, impresión por impresión, el CTR del mejor brazo menos el CTR del brazo mostrado. Se calcula con los CTR reales, así que solo existe en el simulador. Mostrar la miniatura 1 cuesta 0.065 − 0.040 = 0.025 clics esperados; la 2, 0.015; la 3, cero.</p>\n')
add(callout('def', 'Matemática de por medio: la cuenta de dos casos', '<p>Al azar, cada miniatura sale un tercio de las veces, así que cada impresión pierde (0.025 + 0.015 + 0) / 3 = 0.0133 clics. En 10 000 impresiones son unos 133. Un epsilon-greedy que ya sabe cuál es la mejor sigue sorteando el 10&#8239;% de las veces: pierde la décima parte, unos 13. Ninguna corrida tuya de epsilon-greedy debería quedar, en promedio, por debajo de eso.</p>'))


def lineas():
    b = [f'<path class="sim-axis" d="M70 20 V190 H640" style="fill: none"/>', t(355, 216, 'impresiones (0 a 10 000)', 'dg-tiny', 'middle'),
         t(62, 24, '133', 'dg-tiny', 'end'), t(62, 194, '0', 'dg-tiny', 'end')]
    esc = 170 / 133.3
    for v, color, lab in [(133.3, 'client', 'azar: 0.0133 por impresión'), (13.3, 'gpu', 'piso de epsilon 0.1')]:
        b.append(poly([(70, 190), (640, 190 - v * esc)], color))
        b.append(t(636, 190 - v * esc - 8, lab, 'dg-small', 'end'))
    return b


fig(6, 'fml076', 'Arrepentimiento esperado: azar contra el piso de epsilon', 'Dos rectas calculadas. Al azar, el arrepentimiento esperado sube 0.0133 clics por impresión y llega a 133 a las 10 000. El piso de epsilon-greedy con 0.1, si ya conociera la mejor miniatura, llega a 13.', 228, lineas(),
    'Son valores esperados calculados, no una corrida. Tus curvas van a ser escalonadas.')
add(figure(ficha('fml077', 'el arrepentimiento', 'El brazo mostrado y los CTR reales de ese momento.', 'Suma el CTR del mejor menos el del mostrado.', 'Una curva que solo sube; su último valor es el número a comparar.',
                 ['mostró miniatura 1:  0.065 - 0.040 = 0.025', 'mostró miniatura 3:  0.065 - 0.065 = 0.000'],
                 'Solo quedan los clics, y una política con suerte parece mejor que una buena.', 'entorno.py (paso 2) y simular.py (paso 4)'),
           '<b>Figura ML07.7.</b> La ficha del arrepentimiento.'))

# ---- epsilon
add('<h3 id="ae-epsilon">Epsilon-greedy: un dado aparte</h3>\n')
add(analogy('Pedir casi siempre tu plato favorito y, una de cada diez visitas, cerrar los ojos y señalar la carta.'))
add(f'<p>Con probabilidad <code>epsilon</code> (0.1), un brazo al azar entre todos, incluido el mejor. Con el resto, el de mayor CTR estimado. Con tres brazos, el que va ganando tiene 0.9 + 0.1/3 = 0.9333 de salir y cada otro, 0.0333. Es la misma cuenta de <a href="{M47}#exploracion-politicas">M47</a> {REF}.</p>\n')
b = [t(20, 26, 'propensiones con la miniatura 2 adelante', 'dg-group')]
for i, (n, p) in enumerate([('miniatura 1', 0.0333), ('miniatura 2', 0.9333), ('miniatura 3', 0.0333)]):
    y = 44 + 34 * i
    b += [t(20, y + 16, n, 'dg-small'), rect(120, y, 540 * p, 24, layer='cache', rx=4), t(128 + 540 * p, y + 16, f'{p:.4f}', 'dg-small dg-mono')]
fig(8, 'fml078', 'Las tres propensiones de epsilon-greedy', 'Barras: la miniatura 2, que va ganando, tiene 0.9333; las otras dos, 0.0333 cada una.', 152, b,
    'El dado no sabe nada: la exploración se reparte igual entre lo prometedor y lo descartado.')

# ---- ucb
add('<h3 id="ae-ucb">UCB1: optimismo ante la duda</h3>\n')
add(analogy('Un entrenador que alinea a quien tiene mejor «nota más beneficio de la duda». Quien jugó tres partidos puede ser un genio; quien jugó trescientos ya mostró lo que es.'))
add(f'<p>UCB1 (<i>upper confidence bound</i>, el límite superior de confianza) no sortea nada. Puntúa cada brazo con su estimado más un bono, y elige el puntaje mayor. Un brazo sin probar tiene bono infinito. Lo publicaron Auer, Cesa-Bianchi y Fischer en 2002 {DOC}.</p>\n')
add(callout('def', 'Matemática de por medio: la raíz y el logaritmo', '<p>El bono es <code>sqrt(2 · ln(total) / n)</code>: <code>total</code> son las impresiones de todos los brazos y <code>n</code>, las de este. El logaritmo crece muy despacio y la división por <code>n</code> baja rápido. Con 1 000 impresiones en total, un brazo con 100 tiene bono <code>sqrt(2 · 6.908 / 100) = 0.37</code>; uno con 900, <code>0.12</code>. Con CTR de 5&#8239;%, el bono es mucho más grande que el estimado, así que UCB1 tarda en decidirse.</p>'))
b = [t(20, 26, 'los dos brazos empatan en estimado (0.05); decide el bono', 'dg-group')]
for i, (n, bono) in enumerate([('100 impresiones, 5 clics', 0.3717), ('900 impresiones, 45 clics', 0.1239)]):
    y = 46 + 40 * i
    b += [t(20, y + 18, n, 'dg-small'), rect(200, y, 1100 * 0.05, 28, layer='db', rx=4),
          rect(200 + 55, y, 1100 * bono, 28, layer='cache', rx=4), t(266 + 1100 * bono, y + 18, f'0.05 + {bono:.4f}', 'dg-small dg-mono')]
b += [t(200, 140, 'estimado'), t(262, 140, 'bono')]
fig(9, 'fml079', 'El puntaje de UCB1', 'Dos brazos con el mismo CTR estimado de 0.05. El que tiene 100 impresiones suma un bono de 0.3717 y gana; el de 900 suma 0.1239.', 152, b,
    'Los números de <code>test_ucb1_el_bono_a_mano</code>.')
add(figure(ficha('fml0710', 'UCB1', 'Impresiones y clics de cada brazo.', 'Estimado más bono; gana el puntaje mayor.', 'Un brazo, sin sorteo: con los mismos conteos, la misma elección.',
                 ['n = [100, 900]   clics = [5, 45]', 'puntaje = [0.4217, 0.1739]  ->  brazo 0'],
                 'El codicioso, que no distingue un 5% medido 100 veces de uno medido 900.', 'politicas.py (paso 3)'),
           '<b>Figura ML07.10.</b> La ficha de UCB1.'))

# ---- thompson
add('<h3 id="ae-thompson">Thompson sampling: sortear lo que podría ser</h3>\n')
add(analogy('Antes de cada salida, imaginas cuán bueno podría ser hoy cada restaurante y vas al que ganó en tu imaginación. Del que conoces mucho imaginas casi siempre lo mismo; del nuevo, cualquier cosa.'))
add(f'<p>En <dfn data-term="thompson-sampling">Thompson sampling</dfn>, para cada brazo se mantiene una distribución de CTR posibles: una Beta(1 + clics, 1 + impresiones sin clic). En cada impresión se sortea un número de cada una y se muestra el brazo del número mayor. William Thompson propuso la idea en 1933 {DOC}.</p>\n')
add(callout('def', 'Matemática de por medio: la distribución Beta', '<p>Beta(a, b) es una curva sobre los valores de 0 a 1 que dice qué CTR son creíbles. Su centro es <code>a / (a + b)</code>. Beta(1, 1) es plana: cualquier CTR da igual. Beta(3, 9), que son 2 clics en 10 impresiones, tiene centro 0.25 y es ancha. Beta(21, 81), 20 clics en 100, tiene centro 0.206 y es angosta.</p>'))


def beta_fig():
    b = [f'<path class="sim-axis" d="M70 20 V180 H700" style="fill: none"/>', t(385, 208, 'CTR posible', 'dg-tiny', 'middle')]
    for v in (0, 0.2, 0.4, 0.6):
        b.append(t(70 + v * 1000, 196, f'{v:g}', 'dg-tiny', 'middle'))
    for a, c, color, lab, lx, ly in [(3, 9, 'client', 'Beta(3, 9): 2 clics en 10', 480, 150), (21, 81, 'gpu', 'Beta(21, 81): 20 en 100', 320, 36)]:
        lb = math.lgamma(a) + math.lgamma(c) - math.lgamma(a + c)
        pts = []
        for i in range(1, 125):
            x = i * 0.005
            y = math.exp((a - 1) * math.log(x) + (c - 1) * math.log(1 - x) - lb)
            pts.append((70 + x * 1000, 180 - y * 15))
        b += [poly(pts, color), t(lx, ly, lab, 'dg-small')]
    return b


fig(11, 'fml0711', 'Dos distribuciones Beta', 'La curva de 2 clics en 10 impresiones es baja y ancha, centrada cerca de 0.25. La de 20 clics en 100 es alta y angosta, centrada cerca de 0.2.', 220, beta_fig(),
    'Las curvas salen de la fórmula de la Beta. Una curva ancha gana el sorteo de vez en cuando: esa es la exploración.')
add(figure(ficha('fml0712', 'Thompson sampling', 'Clics e impresiones sin clic de cada brazo.', 'Sortea una Beta por brazo y toma la mayor.', 'Un brazo al azar, con más probabilidad para lo que puede ser mejor.',
                 ['Beta(5, 96), Beta(46, 855)  sorteo: 0.071, 0.049', 'gana el brazo 0 esta vez'],
                 'La exploración no se concentra en lo dudoso: se reparte o no existe.', 'politicas.py (paso 3)'),
           '<b>Figura ML07.12.</b> La ficha de Thompson. El sorteo del ejemplo es ilustrativo.'))

# ---- semillas
add('<h3 id="ae-semillas">Varias semillas y la diferencia pareada</h3>\n')
add(analogy('Decidir qué moneda está cargada con un solo tiro de cada una.'))
add(f'<p>Una corrida es una sola historia de suerte. Con 30 semillas tienes 30 historias, y puedes dar la media, el percentil 10 y el 90. Para comparar dos políticas, resta semilla por semilla: las dos vieron la misma suerte, así que la resta tiene mucho menos ruido (<a href="{ML1}#ae-pareada">ML01</a>).</p>\n')
b = [t(20, 26, 'semilla', 'dg-group'), t(120, 26, 'política A', 'dg-group'), t(250, 26, 'política B', 'dg-group'), t(380, 26, 'A − B', 'dg-group'),
     t(500, 26, '(valores de ejemplo)')]
for i, (s, a, c) in enumerate([('0', 40, 52), ('1', 95, 103), ('2', 22, 37)]):
    y = 40 + 34 * i
    b += [rect(20, y, 460, 28, rx=6), t(40, y + 18, s, 'dg-small dg-mono'), t(140, y + 18, str(a), 'dg-small dg-mono'),
          t(270, y + 18, str(c), 'dg-small dg-mono'), t(390, y + 18, str(a - c), 'dg-small dg-mono')]
b += [t(500, 74, 'A y B varían mucho entre semillas;', 'dg-small'), t(500, 94, 'la resta, mucho menos.', 'dg-small')]
fig(13, 'fml0713', 'La diferencia semilla por semilla', 'Tres semillas con valores de ejemplo: A pierde 40, 95 y 22; B, 52, 103 y 37. Cada una varía mucho, pero A menos B da menos 12, menos 8 y menos 15.', 150, b,
    'La semilla 1 fue difícil para las dos; en la resta eso se cancela.')

# ---- retraso
add('<h3 id="ae-retraso">Cuando la recompensa llega tarde</h3>\n')
add(analogy('Mandas tres invitaciones y, al minuto, nadie contestó. Contarlo como tres «no» es tan falso como esperar para siempre.'))
add('<p>Un clic puede tardar; una compra, días. Mientras tanto, la política tiene que seguir decidiendo. Hay que fijar una <b>ventana</b>: pasado ese plazo, sin clic es un no. La pregunta es cuándo se entera la política de cada cosa, y hay tres respuestas.</p>\n')
b = [t(20, 24, 'impresión en t = 10, ventana de 5; el clic llega en t = 11', 'dg-group')]
for i, (modo, ev) in enumerate([('esperar', [(15, 'ver + clic')]), ('contar_ya', [(10, 'ver'), (11, 'clic')]), ('al_llegar', [(11, 'ver + clic')])]):
    y = 58 + 62 * i
    b += [t(20, y + 4, modo, 'dg-small dg-mono'), f'<path class="sim-grid" d="M130 {y} H720"/>']
    for k, (tt, lab) in enumerate(ev):
        x = 150 + (tt - 10) * 100
        b += [f'<circle cx="{x}" cy="{y}" r="6" style="fill: var(--l-cache)"/>', t(x, y - 12 if k == 0 else y + 20, lab, 'dg-tiny', 'middle')]
for tt in range(10, 16):
    b.append(t(150 + (tt - 10) * 100, 218, f't = {tt}', 'dg-tiny', 'middle'))
fig(14, 'fml0714', 'Tres momentos para enterarse', 'Una línea de tiempo por modo. esperar entrega ver y clic juntos en t = 15; contar_ya cuenta la vista en t = 10 y el clic en t = 11; al_llegar cuenta las dos cosas en t = 11, y si no hubiera clic contaría la vista en t = 15.', 228, b,
    'Los tres casos de <code>test_cuando_se_entera_de_un_clic</code>.')
add('<p><code>esperar</code> es correcto y lento. <code>contar_ya</code> hunde el estimado durante la ventana: ve la impresión antes que su clic. <code>al_llegar</code> hace lo contrario: los clics entran enseguida y los «no» tarde, así que el estimado sube.</p>\n')

# ---- cambio
add('<h3 id="ae-cambio">Un CTR que cambia</h3>\n')
add(analogy('El atajo que era perfecto hasta que empezó la obra. Si promedias todos tus viajes del año, sigues tomándolo por meses.'))
add('<p>Los conteos de una política asumen que el mundo no se mueve. Con 5 000 impresiones de historia, un cambio de CTR tarda muchísimo en mover el promedio. El arreglo más simple es un <b>descuento</b>: en cada impresión, todos los conteos se multiplican por 0.999 antes de sumar la nueva. La memoria queda limitada a unas 1 / (1 − 0.999) = 1 000 impresiones.</p>\n')


def olvido():
    b = [f'<path class="sim-axis" d="M70 20 V170 H690" style="fill: none"/>', t(380, 198, 'impresiones de antigüedad', 'dg-tiny', 'middle'),
         t(62, 24, '1', 'dg-tiny', 'end'), t(62, 174, '0', 'dg-tiny', 'end')]
    for k in (0, 1000, 2000, 3000):
        b.append(t(70 + k * 0.2, 186, str(k), 'dg-tiny', 'middle'))
    b += [poly([(70, 20), (670, 20)], 'client'), t(660, 36, 'sin descuento: todo pesa 1', 'dg-small', 'end'),
          poly([(70 + k * 0.2, 170 - 150 * 0.999 ** k) for k in range(0, 3001, 100)], 'cache'), t(290, 120, 'descuento 0.999: 0.999^k', 'dg-small')]
    return b


fig(15, 'fml0715', 'Cuánto pesa una observación vieja', 'Sin descuento, una observación pesa 1 para siempre. Con descuento 0.999, una de hace 1 000 impresiones pesa 0.37 y una de hace 3 000, 0.05.', 208, olvido(),
    'Las dos curvas se calculan. El costo de olvidar es explorar para siempre.')

# ---- contextual
add('<h3 id="ae-contextual">El contexto: la mejor depende de quién mira</h3>\n')
add(analogy('El mismo vendedor no le ofrece lo mismo a quien entra con botas de montaña que a quien entra de traje.'))
add(f'<p>En el segundo mundo de la guía, cada impresión trae dos datos: si la persona mira acción y si está en el teléfono. El CTR de cada miniatura es una suma de pesos, y la mejor cambia según el caso. Un <dfn data-term="bandit-contextual">bandit contextual</dfn> aprende esos pesos (<a href="{M47}#contextual">M47</a>).</p>\n')
add(table(['Contexto', 'Frecuencia', 'Miniatura 1', 'Miniatura 2', 'Miniatura 3'], [
    ['ni acción ni teléfono', '0.2', '0.040', '0.030', '<b>0.050</b>'],
    ['solo teléfono', '0.3', '<b>0.050</b>', '0.030', '0.045'],
    ['solo acción', '0.2', '0.040', '<b>0.080</b>', '0.030'],
    ['acción y teléfono', '0.3', '0.050', '<b>0.080</b>', '0.025'],
    ['promedio', '1', '0.046', '0.055', '0.037'],
], right=(1, 2, 3, 4)))
add('<p>La cuenta: quien ignora el contexto, en el mejor caso, muestra siempre la miniatura 2 y saca 0.055 por impresión. Quien elige según el contexto saca 0.2·0.050 + 0.3·0.050 + 0.2·0.080 + 0.3·0.080 = 0.065. La diferencia, 0.010, son 100 clics en 10 000 impresiones que ningún Thompson sin contexto puede recuperar.</p>\n')
b = [t(20, 26, 'x = [1, mira acción, teléfono]', 'dg-group')]
for i, (n, th, p) in enumerate([('miniatura 1', '[0.040, 0.000, 0.010]', '0.040'), ('miniatura 2', '[0.030, 0.050, 0.000]', '0.080'), ('miniatura 3', '[0.050, -0.020, -0.005]', '0.030')]):
    y = 44 + 40 * i
    b += [rect(160, y, 230, 30, layer='gpu', rx=6), t(20, y + 19, n, 'dg-small'), t(275, y + 19, th, 'dg-small dg-mono', 'middle'),
          edge('fml0716', f'M392 {y + 15} H470'), rect(474, y, 100, 30, 'dg-ok' if i == 1 else 'dg-box', rx=6), t(524, y + 19, p, 'dg-small dg-mono', 'middle')]
b += [t(474, 176, 'con x = [1, 1, 0]'), t(160, 176, 'theta, oculto para la política')]
fig(16, 'fml0716', 'El CTR como producto theta por x', 'Cada miniatura tiene tres pesos. Para x igual a 1, 1, 0, los productos dan 0.040, 0.080 y 0.030: gana la miniatura 2.', 188, b,
    'El entorno usa theta para sortear; LinUCB tiene que estimarlo.')
add(figure(ficha('fml0717', 'el bandit contextual', 'El vector x de la impresión y lo aprendido por brazo.', 'Estima theta · x y suma un bono por duda.', 'Un brazo distinto según quién mira.',
                 ['x = [1, 0, 1]: miniatura 1 (0.050)', 'x = [1, 1, 1]: miniatura 2 (0.080)'],
                 'Se queda con la mejor en promedio (0.055) y pierde 0.010 por impresión.', 'contextual.py (paso 7)'),
           '<b>Figura ML07.17.</b> La ficha del bandit contextual.'))

# ---- propension
add('<h3 id="ae-propension">La propensión: la columna que no se puede reconstruir</h3>\n')
add(analogy('Una encuesta donde a unos barrios se los llamó tres veces más que a otros. Para estimar la ciudad, cada respuesta tiene que pesar al revés de lo fácil que fue conseguirla.'))
add(f'<p>La <dfn data-term="propension">propensión</dfn> es la probabilidad que tenía la acción elegida en el momento de elegirla. Con ella, el estimador <dfn data-term="ips">IPS</dfn> (<i>inverse propensity scoring</i>) responde qué habría pasado con otra política: suma clic / propensión en las filas que coinciden y divide por <b>todas</b> las filas. M47 la anticipa en <a href="{M47}#exploracion-politicas">las políticas</a> y M43 la pide en <a href="{M43}#log">el log</a>.</p>\n')
b = [t(20, 26, 'el log', 'dg-group'), t(40, 50, 'brazo'), t(120, 50, 'propensión'), t(230, 50, 'clic'), t(310, 50, 'clic / p')]
for i, (a, p, c, w) in enumerate([('0', '0.75', '1', '1.333'), ('0', '0.75', '0', '0'), ('0', '0.75', '0', '0'), ('1', '0.25', '1', '4')]):
    y = 60 + 32 * i
    b += [rect(20, y, 360, 26, 'dg-ok' if a == '0' else 'dg-box', rx=6), t(52, y + 17, a, 'dg-small dg-mono'), t(140, y + 17, p, 'dg-small dg-mono'),
          t(238, y + 17, c, 'dg-small dg-mono'), t(316, y + 17, w, 'dg-small dg-mono')]
b += [t(420, 80, '«siempre el brazo 0»', 'dg-group'), t(420, 104, 'ingenuo: 1 de 3 = 0.333', 'dg-small'), t(420, 124, 'IPS: 1.333 / 4 = 0.333', 'dg-small'),
      t(420, 160, '«siempre el brazo 1»', 'dg-group'), t(420, 184, 'IPS: 4 / 4 = 1.0', 'dg-small'), t(420, 204, 'una sola fila: muy ruidoso', 'dg-tiny')]
fig(18, 'fml0718', 'IPS sobre cuatro decisiones', 'Cuatro filas de log: el brazo 0 tres veces con propensión 0.75 y un clic; el brazo 1 una vez con 0.25 y un clic. IPS para el brazo 0 da 0.333 y para el brazo 1 da 1.0.', 216, b,
    'El log de <code>test_ips_a_mano</code>. Con un solo contexto, ingenuo e IPS coinciden para el brazo 0; la falla 4 muestra cuándo no.')
add(figure(ficha('fml0719', 'la propensión registrada', 'La política y su estado en el instante de decidir.', 'Calcula la probabilidad de la acción y la guarda.', 'Un log con el que se puede evaluar otra política.',
                 ['{"contexto": [1,1,0], "brazo": 1,', ' "propension": 0.9333, "clic": 0}'],
                 'El estado de la política ya cambió: la probabilidad no se recupera del log.', 'registro.py (paso 8)'),
           '<b>Figura ML07.19.</b> La ficha de la propensión.'))

# ---- bucle
add('<h3 id="ae-bucle">El bucle de retroalimentación</h3>\n')
add(analogy('La canción que suena en la radio porque es popular, y es popular porque suena en la radio.'))
add(f'<p>El sistema muestra, la gente hace clic en lo que ve, y el modelo aprende de esos clics. Veinte ítems idénticos pueden terminar con uno dominando solo porque tuvo suerte el primer día. Es el <dfn data-term="bucle-retroalimentacion">bucle de retroalimentación</dfn> de <a href="{M47}#bucle">M47</a>. Además, el <dfn data-term="sesgo-posicion">sesgo de posición</dfn> hace que el primer lugar reciba más clics por estar primero.</p>\n')
b = []
for i, (lab, sub) in enumerate([('Ordenar', 'por clics'), ('Mostrar', '5 de 20'), ('Mirar', 'más arriba'), ('Contar', 'clics')]):
    x = 20 + i * 190
    b += [rect(x, 30, 150, 56, layer='cache'), t(x + 75, 54, lab, 'dg-label', 'middle'), t(x + 75, 72, sub, 'dg-tiny', 'middle')]
    if i < 3:
        b.append(edge('fml0720', f'M{x + 152} 58 H{x + 186}'))
b += [edge('fml0720', 'M665 88 V116 H95 V90', dashed=True), t(380, 110, 'lo contado decide lo que se muestra', 'dg-tiny', 'middle')]
for i in range(5):
    e = 1 / math.log2(i + 2)
    b += [t(20, 152 + 24 * i, f'lugar {i + 1}', 'dg-small'), rect(100, 140 + 24 * i, 400 * e, 16, layer='client', rx=3),
          t(108 + 400 * e, 152 + 24 * i, f'{e:.3f}', 'dg-tiny dg-mono')]
b.append(t(560, 152, 'probabilidad de mirar', 'dg-small'))
b.append(t(560, 170, '1 / log2(lugar + 1)', 'dg-tiny dg-mono'))
fig(20, 'fml0720', 'El ciclo y el examen por posición', 'Ordenar por clics, mostrar cinco de veinte, mirar más los de arriba, contar clics y volver a ordenar. Debajo, la probabilidad de mirar cada lugar: 1, 0.631, 0.5, 0.431 y 0.387.', 264, b,
    'Con un CTR de 5&#8239;% en todos, los cinco lugares suman 0.05 × 2.949 = 0.147 clics por sesión.')
add(figure(ficha('fml0721', 'el bucle', 'Clics de lo que el sistema mostró.', 'Ordena por esos clics y vuelve a mostrar.', 'Impresiones cada vez más concentradas.',
                 ['20 ítems con CTR 0.05', 'si no hay exploración, los primeros se quedan'],
                 'Sin medir la concentración (Gini), el daño no se ve en el CTR total.', 'bucle.py (paso 9)'),
           '<b>Figura ML07.21.</b> La ficha del bucle.'))
