# ML07, parte 2: comandos, dependencias, infraestructura y el paso a paso en tres hitos.


def W(path, que, quien, entra, sale, where, pseudo, plan, lang='python'):
    return Walk(lang, path, que, quien, entra, sale, where, pseudo).from_file(rd(path), plan).html()


def F(n, fid, title, desc, steps, caption, layer='service'):
    add(figure(flow(fid, title, desc, steps, layer=layer), f'<b>Figura ML07.{n}.</b> {caption}'))


# ---------------------------------------------------------------- endpoints
add('<h2 id="endpoints">Los endpoints: aquí son comandos</h2>\n')
add('<p>Esta guía no tiene API HTTP: nadie más que tú le pide nada al simulador. La interfaz es la terminal, con seis subcomandos de <code>bandits</code> y un script de fallas.</p>\n')
add(table(['Comando', 'Qué hace'], [
    ['<code>uv run bandits una thompson</code>', 'Una política, una semilla: impresiones por miniatura, clics y arrepentimiento. Opciones <code>--n</code> y <code>--semilla</code>.'],
    ['<code>uv run bandits comparar</code>', 'Las cinco políticas con 30 semillas, la tabla, el CSV y la diferencia contra el codicioso. Opciones <code>--n</code> y <code>--semillas</code>.'],
    ['<code>uv run bandits contextual</code>', 'Azar, Thompson sin contexto y LinUCB en el mundo con contexto, con 10 semillas.'],
    ['<code>uv run bandits registrar</code>', 'Corre LinUCB con exploración y escribe 50 000 decisiones en <code>datos/decisiones.jsonl</code>. Opciones <code>--n</code>, <code>--semilla</code> y <code>--epsilon</code>.'],
    ['<code>uv run bandits evaluar</code>', 'Lee el log y compara el promedio ingenuo, IPS y el valor real.'],
    ['<code>uv run bandits bucle</code>', 'El bucle de retroalimentación en tres modos. Opción <code>--semilla</code>.'],
    ['<code>uv run python fallas.py tardia</code>, <code>cambio</code>, <code>semilla</code> o <code>propension</code>', 'Provoca una de las cuatro fallas.'],
    ['<code>uv run pytest</code>', 'Las pruebas, sin red.'],
]))
b = []
for i, (cmd, out) in enumerate([('una, comparar', 'pantalla y comparacion.csv'), ('contextual', 'pantalla'), ('registrar', 'decisiones.jsonl'), ('evaluar', 'lee el .jsonl'), ('bucle', 'pantalla')]):
    y = 16 + 40 * i
    b += [rect(20, y, 220, 30, layer='client', rx=6), t(130, y + 20, cmd, 'dg-small dg-mono', 'middle'), edge('fml0723', f'M242 {y + 15} H390'),
          rect(394, y, 260, 30, layer='db', rx=6), t(524, y + 20, out, 'dg-small', 'middle')]
fig(23, 'fml0723', 'Qué deja cada comando', 'una y comparar imprimen en pantalla y comparar además escribe comparacion.csv; contextual y bucle solo imprimen; registrar escribe decisiones.jsonl y evaluar lo lee.', 216, b,
    'Solo dos comandos escriben en disco. El orden importa en un caso: <code>evaluar</code> necesita <code>registrar</code>.')

# ---------------------------------------------------------------- dependencias
add('<h2 id="dependencias">Las dependencias</h2>\n')
add(table(['Paquete', 'Versión', 'Para qué'], [
    ['<code>numpy</code>', '2.5.5', 'El azar con semilla, las Beta, las matrices de LinUCB y los percentiles.'],
    ['<code>pytest</code>', '9.2.0', 'Las pruebas. Solo en desarrollo.'],
    ['<code>hatchling</code>', 'sin fijar', 'Empaqueta el proyecto para que exista el comando <code>bandits</code>.'],
]))
add(f'<p>Las versiones se comprobaron en PyPI el 2026-12-28 {DOC}. El resto es biblioteca estándar: <code>argparse</code>, <code>csv</code>, <code>json</code> y <code>dataclasses</code>. No hay una biblioteca de bandits: las cinco políticas caben en 125 líneas y escribirlas es la guía.</p>\n')

# ---------------------------------------------------------------- infraestructura
add('<h2 id="infraestructura">La infraestructura</h2>\n')
add('<p>No hay. Ni Docker Compose, ni base de datos, ni servidor. La víctima de esta guía, el sistema que se rompe de verdad, es el simulador de clics con sus fallas. Lo único que persiste son dos archivos en <code>datos/</code>, que se pueden borrar y volver a generar.</p>\n')
F(24, 'fml0724', 'De la terminal al disco', 'La terminal arranca un proceso de Python, que simula en memoria y escribe en la carpeta datos. Al terminar, el proceso desaparece.',
  [('terminal', 'uv run …'), ('proceso', 'simula en memoria'), ('datos/', 'CSV y JSONL'), ('fin', 'nada queda vivo')], 'Toda la infraestructura.', 'client')

# ---------------------------------------------------------------- paso a paso
add('<h2 id="paso-a-paso">Paso a paso</h2>\n')
add(hito(1, 3, 150, 'Un mundo y cinco políticas', 'El proyecto, el simulador de clics, las cinco políticas y el bucle que las hace jugar. Al final, <code>bandits una thompson</code> reparte 10 000 impresiones.',
         [('paso-proyecto', 'El proyecto y sus números'), ('paso-entorno', 'El simulador de clics'), ('paso-politicas', 'Las cinco políticas'),
          ('paso-simular', 'El bucle'), ('paso-cli', 'La línea de comandos')]))

# ---------- paso 1
add(step('paso-proyecto', 'Paso 1. El proyecto y sus números',
         step_map('config', 'Una carpeta vacía.', 'Un paquete instalable con todos los números en un archivo.', 'El experimento queda escrito antes de correrlo.', '<a href="#ae-simulador">Un mundo donde sabes la respuesta</a>', 'unos 15 min'), ''))
add('<p>El experimento se define antes de mirar resultados: cuántas miniaturas, con qué CTR, cuántas impresiones y cuántas semillas. Todo vive en <code>config.py</code>.</p>\n')
F(25, 'fml0725', 'Los archivos del proyecto', 'En la raíz, pyproject.toml y fallas.py; dentro, el paquete bandits con config, entorno, políticas y el resto; aparte, la carpeta tests.',
  [('raíz', 'pyproject, fallas'), ('bandits/', 'nueve módulos'), ('tests/', 'cinco archivos'), ('datos/', 'se genera')], 'Cómo queda la carpeta.')
add(why('Un paquete con <code>pyproject.toml</code> y los números en <code>config.py</code>.', 'Un cuaderno de notas con los números repartidos: después no sabes qué corrida usó qué.', 'Cambiar un CTR después de ver los resultados y olvidar que lo cambiaste.'))
add(code('bash', 'mkdir bandits tests'))
add(whole('toml', 'pyproject.toml', rd('pyproject.toml'), 'Declara el paquete, sus dos dependencias y el comando <code>bandits</code>.', '<code>uv</code>.', 'Nada.', 'El entorno virtual.', 'terminal'))
add(whole('text', '.python-version', rd('.python-version'), 'Fija la versión de Python para uv.', '<code>uv</code>.', 'Nada.', 'Python 3.13.', 'terminal'))
add(whole('text', '.gitignore', rd('.gitignore'), 'Deja fuera de git el entorno, las cachés y los resultados.', 'git.', 'Nada.', 'Nada.', 'csv log'))
add(whole('python', 'bandits/__init__.py', rd('bandits/__init__.py'), 'Convierte la carpeta en un paquete.', 'Python.', 'Nada.', 'Nada.', 'cli'))
add(W('bandits/config.py', 'Guarda todos los números del experimento.', 'Casi todos los módulos.', 'La variable opcional <code>BANDITS_DATOS</code>.', 'Constantes.', 'config',
      ['Decidir dónde se escriben los resultados.', 'Fijar las tres miniaturas, sus CTR, las impresiones y las semillas.', 'Fijar las perillas de cada política.', 'Fijar los pesos del mundo con contexto y el tamaño del bucle.'],
      [('"""', [('DATOS =', 'La carpeta de resultados; una variable de entorno la cambia.'),
                ('CTR =', 'El secreto del simulador: 4, 5 y 6.5&#8239;%.'),
                ('IMPRESIONES =', 'El largo de una corrida y cuántas historias de suerte se comparan.'),
                ('EPSILON =', 'La parte de exploración, las pruebas del codicioso y los sorteos para estimar propensiones.')]),
       ('# Bandit contextual', [('THETA =', 'Una fila de pesos por miniatura: base, acción y teléfono.'),
                                ('ALFA =', 'Cuánto pesa la duda y cuánto se regulariza LinUCB.'),
                                ('ITEMS =', 'El bucle de M47: 20 ítems, 30 días, 1 000 sesiones, 5 lugares y el mismo CTR para todos.')])]))
add(predict('ml07-p-proyecto'))
add(try_('''uv sync
uv run python -c "from bandits import config; print(config.CTR)"''', '<code>uv sync</code> crea <code>.venv</code> e instala numpy, pytest y el proyecto. El segundo comando imprime <code>(0.04, 0.05, 0.065)</code>.'))
add(errs([("ModuleNotFoundError: No module named 'bandits'", 'corriste <code>python</code> sin <code>uv run</code>, o fuera de la carpeta del proyecto.')]))

# ---------- paso 2
add(step('paso-entorno', 'Paso 2. El simulador de clics',
         step_map('entorno', 'Los CTR, cuántas impresiones y una semilla.', 'Un objeto que responde clic o no, y cuánto se perdió.', 'Ya existe una respuesta correcta.', '<a href="#ae-arrepentimiento">El arrepentimiento</a>', 'unos 20 min'), ''))
add('<p>El entorno sortea toda la suerte al nacer y guarda una tabla de CTR por impresión. La tabla permite cambiar el CTR a mitad de camino, que hará falta en la falla 2.</p>\n')
b = [t(20, 26, 'suerte[t, brazo]: n × 3', 'dg-group'), t(400, 26, 'tabla[t, brazo]: n × 3', 'dg-group')]
for i, lab in enumerate(['t = 0', 't = 1', 't = 4 999', 't = 5 000']):
    y = 40 + 30 * i
    new = i == 3
    b += [t(20, y + 17, lab, 'dg-tiny dg-mono')]
    for j, v in enumerate(['0.64', '0.27', '0.04'] if i == 0 else ['0.02', '0.81', '0.91'] if i == 1 else ['0.54', '0.11', '0.73'] if i == 2 else ['0.08', '0.43', '0.60']):
        b += [rect(90 + 80 * j, y, 72, 24, rx=4), t(126 + 80 * j, y + 16, v, 'dg-tiny dg-mono', 'middle')]
    for j, v in enumerate(['0.090' if new else '0.040', '0.050', '0.065']):
        b += [rect(470 + 80 * j, y, 72, 24, 'dg-warnbox' if new and j == 0 else 'dg-box', rx=4), t(506 + 80 * j, y + 16, v, 'dg-tiny dg-mono', 'middle')]
    b.append(t(400, y + 17, lab, 'dg-tiny dg-mono'))
fig(26, 'fml0726', 'Las dos tablas del entorno', 'A la izquierda la tabla de suerte, con un número por impresión y brazo. A la derecha la tabla de CTR, igual en cada fila hasta que un cambio reemplaza las filas desde una impresión.', 170, b,
    'Con <code>cambio=(5 000, …)</code>, las filas desde ahí tienen otros CTR. La suerte es de ejemplo.')
add(why('Sortear la suerte completa al construir.', 'Sortear en cada clic: el número dependería de cuántas veces preguntó la política antes, y dos políticas ya no verían la misma suerte.', 'La tabla ocupa n × 3 números; con millones de brazos no serviría.'))
add(W('bandits/entorno.py', 'Sabe el CTR real y responde si hay clic.', '<code>simular.py</code> y <code>varias.py</code>.', 'CTR, n, semilla y un cambio opcional.', '0 o 1, y el arrepentimiento de una elección.', 'entorno',
      ['Sortear un número por impresión y brazo.', 'Repetir los CTR en una tabla de n filas.', 'Si hay cambio, reemplazar las filas desde esa impresión.', 'Ante una pregunta, comparar el número con el CTR de esa fila.', 'El arrepentimiento es el mejor CTR de la fila menos el elegido.'],
      [('"""', [('rng = np.random', 'Un generador propio con semilla.'),
                ('self.suerte =', 'La suerte de todas las impresiones, por adelantado.'),
                ('self.tabla =', 'El mismo vector de CTR en cada fila.'),
                ('self.tabla[desde:]', 'Desde esa impresión, el mundo es otro.')]),
       ('@property', [('def brazos', 'Cuántas opciones hay.'),
                      ('return int(self.suerte', 'Clic si el número sorteado cae por debajo del CTR.'),
                      ('return float(fila.max()', 'Cero para el mejor de ese momento, aunque el clic haya salido mal.')])]))
add(predict('ml07-p-entorno'))
add(try_('''uv run python -c "from bandits.entorno import Entorno; e = Entorno((0.04, 0.05, 0.065), 3, 0); print(round(e.arrepentimiento(0, 0), 3), e.brazos)"''', 'Imprime <code>0.025 3</code>: la cuenta de 0.065 − 0.040.'))
add(errs([('IndexError: index 3 is out of bounds for axis 0 with size 3', 'preguntaste por una impresión que no existe: <code>t</code> va de 0 a n − 1.')]))

# ---------- paso 3
add(step('paso-politicas', 'Paso 3. Las cinco políticas',
         step_map('politicas config', 'Los conteos de impresiones y clics.', 'Un brazo elegido y la probabilidad de cada uno.', 'Aparecen las líneas base y las tres formas de explorar.', '<a href="#ae-thompson">Thompson sampling</a>', 'unos 45 min'), ''))
add('<p>Las cinco comparten el mismo estado, dos arreglos con un número por brazo, y los mismos tres verbos: <code>elegir</code>, <code>ver</code> y <code>clic</code>. Separar <code>ver</code> de <code>clic</code> parece de más hasta que los clics llegan tarde.</p>\n')
b = [t(20, 26, 'el estado de una política', 'dg-group')]
for j, h in enumerate(['miniatura 1', 'miniatura 2', 'miniatura 3']):
    b.append(t(190 + 130 * j, 46, h, 'dg-small', 'middle'))
for i, (lab, vals) in enumerate([('n (impresiones)', ['100', '120', '900']), ('c (clics)', ['3', '7', '60']), ('c / n', ['0.030', '0.058', '0.067'])]):
    y = 56 + 34 * i
    b.append(t(20, y + 18, lab, 'dg-small dg-mono'))
    for j, v in enumerate(vals):
        b += [rect(130 + 130 * j, y, 120, 28, layer='cache' if i < 2 else None, rx=6), t(190 + 130 * j, y + 18, v, 'dg-small dg-mono', 'middle')]
b += [t(540, 84, 'ver(2): n[2] += 1', 'dg-small dg-mono'), t(540, 118, 'clic(2): c[2] += 1', 'dg-small dg-mono'), t(540, 152, 'elegir(): solo lee', 'dg-small dg-mono')]
fig(27, 'fml0727', 'La estructura de datos de una política', 'Dos arreglos de un número por brazo, impresiones y clics, con valores de ejemplo; el estimado es el cociente. ver suma en n, clic suma en c y elegir solo lee.', 168, b,
    'Todo lo que una política sin contexto sabe del mundo cabe en seis números.')
add(why('Una clase base con los conteos, y <code>propensiones</code> en cada política.', 'Cinco funciones sueltas con su propio estado: comparar, registrar y olvidar habría que escribirlo cinco veces.', 'Calcular la propensión después de actualizar los conteos: sería la de la decisión siguiente.'))
add('<p>Thompson es el caso raro: la probabilidad de que un brazo gane el sorteo no tiene una fórmula cerrada con varios brazos. Se estima sorteando 1 000 veces y contando. Se suma 1 a cada cuenta para que ningún brazo quede con propensión 0, que después no se podría dividir.</p>\n')
F(28, 'fml0728', 'La propensión de Thompson por simulación', 'Sortear 1000 filas de Betas, ver qué brazo gana cada fila, contar las victorias y dividir victorias más 1 por 1000 más el número de brazos.',
  [('Sortear', '1 000 × K Betas'), ('Ganador', 'el mayor por fila'), ('Contar', 'victorias'), ('Dividir', '(v + 1) / (1000 + K)')], 'Con dos brazos y uno que gana siempre: 1001/1002 y 1/1002.', 'cache')
add(W('bandits/politicas.py', 'Define las cinco formas de decidir.', '<code>simular.py</code>, <code>varias.py</code> y la CLI.', 'Los conteos por brazo y un generador de azar.', 'Un brazo, y las probabilidades de cada uno.', 'politicas',
      ['Guardar impresiones y clics por brazo; con descuento, achicar todo antes de sumar.', 'Azar: cualquiera.', 'Codicioso: 20 pruebas cada uno y después el mayor.', 'Epsilon-greedy: una de cada diez al azar, si no el mayor.', 'UCB1: estimado más bono.', 'Thompson: sortear una Beta por brazo.', 'Elegir la política por su nombre.'],
      [('"""', [('self.n =', 'Los dos conteos, en cero.'),
                ('def ver', 'Con <code>descuento</code> 1 no cambia nada; con 0.999, lo viejo se desvanece.')]),
       ('def clic', [('self.c[brazo] += 1', 'El clic puede llegar en otro momento que la vista.'),
                     ('return self.c /', 'CTR estimado; 0 para lo que nunca se mostró.'),
                     ('def propensiones', 'Por defecto, todo el peso en lo que elige: sirve para las políticas sin sorteo.')]),
       ('class Azar', [('return int(rng.integers', 'Ignora los conteos: es el piso.'),
                       ('return np.full', 'Un tercio cada uno.')]),
       ('class Codicioso', [('cortos =', 'Los brazos con menos de 20 pruebas; se prueban en orden.'),
                            ('return int(np.argmax', 'Después, solo explota.')]),
       ('class EpsilonGreedy', [('if rng.random() < self.epsilon', 'El dado de exploración.'),
                                ('p = np.full', 'La parte que se reparte entre todos.'),
                                ('p[np.argmax', 'El resto, para el que va ganando.')]),
       ('class UCB1', [('bono =', 'La raíz de M47: crece despacio con el total y baja con <code>n</code>.'),
                       ('return np.where', 'Un brazo sin probar gana por definición.')]),
       ('class Thompson', [('a = 1 + self.c', 'Los parámetros de la Beta; el <code>maximum</code> protege de clics que llegan antes que su vista.'),
                           ('return rng.beta', 'Un sorteo por brazo, o una matriz de <code>veces</code> sorteos.'),
                           ('ganadores =', 'Quién gana cada sorteo.'),
                           ('return (veces + 1)', 'Nunca 0, y las propensiones suman 1.')]),
       ('POLITICAS =', [('POLITICAS =', 'Del nombre a la clase.'),
                        ('raise ValueError', 'Un nombre mal escrito falla enseguida.')])]))
add(predict('ml07-p-politicas'))
add(try_('''uv run python -c "from bandits.politicas import UCB1; import numpy as np; p = UCB1(2); p.n = np.array([100.0, 900.0]); p.c = np.array([5.0, 45.0]); print(p.puntajes().round(4))"''', 'Imprime <code>[0.4217 0.1739]</code>: el 0.05 de los dos, más el bono de la figura ML07.9.'))
add(errs([('ValueError: política desconocida: ucb', 'los nombres son <code>azar</code>, <code>codicioso</code>, <code>epsilon</code>, <code>ucb1</code> y <code>thompson</code>.')]))

# ---------- paso 4
add(step('paso-simular', 'Paso 4. El bucle que las hace jugar',
         step_map('simular entorno politicas', 'Una política, un entorno y una semilla.', 'La curva de arrepentimiento, las impresiones por brazo y los clics.', 'El tiempo entra en juego, incluido el retraso.', '<a href="#ae-retraso">La recompensa tarde</a>', 'unos 30 min'), ''))
add('<p>Sin retraso, el bucle es elegir, preguntar, aprender. Con retraso, cada cosa que la política tiene que saber se anota en una <b>cola</b>: un diccionario de número de impresión a lista de sucesos.</p>\n')
b = [t(20, 26, 'cola: impresión → sucesos (modo esperar, retraso 100; ejemplo)', 'dg-group')]
for i, (k, v) in enumerate([('110', '("ver", 2), ("clic", 2)'), ('111', '("ver", 0)'), ('112', '("ver", 1)')]):
    y = 40 + 36 * i
    b += [rect(20, y, 80, 28, layer='client', rx=6), t(60, y + 18, k, 'dg-small dg-mono', 'middle'), edge('fml0729', f'M102 {y + 14} H150'),
          rect(154, y, 300, 28, rx=6), t(170, y + 18, v, 'dg-small dg-mono')]
b += [t(480, 58, 'antes de decidir en t:', 'dg-small'), t(480, 78, 'aplicar lo de t − 1', 'dg-small'), t(480, 108, 'lo que cae después de n', 'dg-small'), t(480, 128, 'nunca llega', 'dg-small')]
fig(29, 'fml0729', 'La cola de sucesos pendientes', 'Un diccionario: la impresión 110 tiene una vista y un clic del brazo 2, la 111 una vista del brazo 0 y la 112 una del brazo 1. Antes de decidir se aplica lo pendiente.', 156, b,
    'Con <code>retraso=0</code> la cola no se usa.')
add(why('Una cola indexada por impresión, con tres modos de anotar.', 'Simular el tiempo con hilos y esperas: sería lento y distinto en cada corrida.', 'Usar el mismo generador de azar para la política y para los retrasos: cambiar de modo cambiaría también las decisiones.'))
add(W('bandits/simular.py', 'Juega una corrida entera.', '<code>varias.py</code> y la CLI.', 'Política, entorno, semilla y opciones de retraso.', 'Una <code>Corrida</code>.', 'simular entorno politicas',
      ['Aplicar lo que llegó.', 'Pedir un brazo y preguntarle al entorno si hubo clic.', 'Si alguien anota, darle la decisión con su propensión.', 'Sumar lo perdido.', 'Contarle a la política ahora, o dejarlo en la cola.'],
      [('"""', [('MODOS =', 'Las tres contabilidades de la recompensa tardía.'),
                ('class Corrida', 'Lo que devuelve una corrida.'),
                ('return float(self.curva[-1])', 'El arrepentimiento total es el último punto de la curva.')]),
       ('def programar', [('llega =', 'El clic tarda de 1 a <code>retraso</code> impresiones.'),
                          ('if modo == "esperar"', 'Todo junto cuando cierra la ventana.'),
                          ('elif modo == "contar_ya"', 'La vista ya; el clic cuando llega.'),
                          ('else:', 'Los clics apenas llegan; los «no», al cerrar.')]),
       ('def aplicar', [('getattr(politica, que)', 'Llama a <code>ver</code> o a <code>clic</code> según el nombre del suceso.'),
                        ('if modo not in MODOS', 'Un modo mal escrito falla antes de empezar.'),
                        ('rng = np.random', 'Dos generadores: decidir y todo lo demás.'),
                        ('cola = defaultdict', 'Pendientes, curva, impresiones y clics.')]),
       ('for t in range', [('aplicar(politica, cola.pop(t - 1', 'Primero, lo que se supo hasta ahora.'),
                           ('if anotar is not None', 'La propensión se calcula antes de aprender del resultado.'),
                           ('if retraso:', 'Con retraso, a la cola.'),
                           ('politica.ver(brazo)', 'Sin retraso, se aprende en el acto.'),
                           ('return Corrida', 'La curva es la suma acumulada de lo perdido.')])]))
add(predict('ml07-p-simular'))
add(try_('''uv run python -c "from bandits.entorno import Entorno; from bandits.politicas import crear; from bandits.simular import correr; e = Entorno((0.04, 0.05, 0.065), 5, 0); correr(crear('thompson', 3), e, 0, anotar=lambda t, b, p, c: print(t, b, round(p, 3), c))"''', 'Cinco líneas con impresión, brazo, propensión y clic. En la primera, la propensión está cerca de 0.33: sin datos, las tres Beta son iguales.'))
add(errs([('ValueError: modo desconocido: al_llegarr', 'los modos son <code>esperar</code>, <code>contar_ya</code> y <code>al_llegar</code>.')]))

# ---------- paso 5
add(step('paso-cli', 'Paso 5. La línea de comandos',
         step_map('cli terminal', 'Lo que escribes en la terminal.', 'La llamada al módulo que toca, y su resultado en pantalla.', 'Ya se puede jugar sin escribir Python.', '<a href="#ae-explorar">Explorar o explotar</a>', 'unos 20 min'), ''))
add('<p>El archivo trae de una vez los seis comandos. Cada uno importa su módulo por dentro, así que <code>una</code> funciona aunque los demás módulos todavía no existan.</p>\n')
F(30, 'fml0730', 'De los argumentos a la función', 'argparse lee el nombre del subcomando, convierte las opciones a sus tipos, elige la función asociada y esa función importa lo que necesita.',
  [('argv', 'una thompson'), ('argparse', 'tipos y opciones'), ('funcion', '_una(a)'), ('import', 'solo lo que usa')], 'El recorrido de un comando.', 'client')
add(why('<code>argparse</code> de la biblioteca estándar, con imports dentro de cada función.', 'Un framework de CLI: otra dependencia para seis comandos.', 'Importar todo arriba: un error en un módulo rompe los seis comandos.'))
add(W('bandits/cli.py', 'Traduce comandos a llamadas.', 'Tú, con <code>uv run bandits</code>.', 'Los argumentos.', 'Texto en pantalla.', 'cli',
      ['Declarar un subcomando por tarea, con sus opciones.', 'Cada función importa su módulo, lo llama e imprime.'],
      [('"""', [('entorno = Entorno', 'Una semilla fija el mundo entero.'),
                ('for nombre, veces, est', 'Por miniatura: cuántas veces se mostró y qué CTR cree que tiene.')]),
       ('def _comparar', [('res = {p', 'Las cinco políticas con las mismas semillas.'),
                          ('if a.semillas < 2', 'Con una semilla no hay intervalo.'),
                          ('media, bajo, alto', 'La resta pareada contra el codicioso.')]),
       ('def _contextual', [('for nombre, politica in', 'Las tres políticas se crean de nuevo en cada semilla.'),
                            ('bajo, alto = np.percentile', 'La media no va sola: percentiles 10 y 90.')]),
       ('def _registrar', [('ruta = registro.registrar', 'Escribe el log.'),
                           ('registro.informe', 'Y lo lee.'),
                           ('for modo in bucle.MODOS', 'Los tres modos con la misma semilla.')]),
       ('def analizador', [('sub = p.add_subparsers', 'Sin subcomando, muestra el uso y sale.'),
                           ('def comando', 'Ata cada nombre a su función.'),
                           ('choices=[', 'Un nombre inválido ni siquiera llega al código.')]),
       ('comando("contextual"', [('comando("contextual"', 'Los otros cuatro comandos y sus opciones.'),
                                 ('def main', 'La entrada que declara <code>pyproject.toml</code>.')])]))
add(predict('ml07-p-cli'))
add(try_('''uv run bandits una azar
uv run bandits una codicioso
uv run bandits una thompson''', 'Cada uno imprime tres líneas de miniaturas, <code>clics</code> y <code>arrepentimiento</code>. Azar reparte cerca de un tercio a cada una y su arrepentimiento ronda 133. Anota los otros dos y no saques conclusiones todavía: es una sola semilla.'))
add(errs([("bandits una: error: argument politica: invalid choice: 'softmax'", 'ese nombre no está en la lista; el mensaje la muestra.')]))
add(done(['El simulador responde clics con un CTR oculto.', 'Cinco políticas eligen, ven y aprenden.', '<code>bandits una</code> mide el arrepentimiento de cualquiera.'],
         'uv run bandits una thompson --semilla 1', 'Las impresiones de las tres líneas suman 10 000.'))

# ---------- hito 2
add(hito(2, 3, 90, 'Comparar y usar contexto', 'Treinta semillas en lugar de una, con la diferencia pareada; y un mundo donde la mejor miniatura depende de quién mira.',
         [('paso-semillas', 'Treinta semillas'), ('paso-contextual', 'El bandit contextual')]))

# ---------- paso 6
add(step('paso-semillas', 'Paso 6. Treinta semillas',
         step_map('varias csv', 'Una política y una lista de semillas.', 'Media, percentiles, parte al mejor brazo y un CSV.', 'Se pasa de una anécdota a una distribución.', '<a href="#ae-semillas">La diferencia pareada</a>', 'unos 25 min'), ''))
b = [t(20, 26, 'finales: un arrepentimiento por semilla (valores de ejemplo)', 'dg-group'), f'<path class="sim-axis" d="M40 90 H720"/>']
for v in [18, 22, 25, 29, 31, 34, 36, 41, 44, 52, 58, 63, 90, 140]:
    b.append(f'<circle cx="{40 + v * 4.5:g}" cy="80" r="6" style="fill: var(--l-cache)"/>')
for v, lab in [(22, 'p10'), (36, 'mediana'), (90, 'p90')]:
    x = 40 + v * 4.5
    b += [f'<path class="dg-feedback" d="M{x} 58 V110"/>', t(x, 126, lab, 'dg-small', 'middle')]
fig(31, 'fml0731', 'La distribución del arrepentimiento entre semillas', 'Puntos de ejemplo sobre una recta: la mayoría entre 20 y 60 y dos muy altos. Se marcan el percentil 10, la mediana y el percentil 90.', 140, b,
    'La cola de la derecha son las semillas donde la política se equivocó de brazo. La media sola la esconde.')
add(why('Media, p10, mediana, p90 y la resta pareada con intervalo del 95&#8239;%.', 'La mejor de 30 corridas, o una sola: cualquiera puede ganar así.', 'El intervalo usa 1.96 errores estándar, una aproximación; con pocas semillas o colas largas es optimista.'))
add(W('bandits/varias.py', 'Repite una política con muchas semillas y resume.', 'La CLI y <code>fallas.py</code>.', 'Nombre, semillas y opciones.', 'Un <code>Resumen</code>, texto y CSV.', 'varias csv',
      ['Por cada semilla, crear mundo y política nuevos, correr y guardar dos números.', 'Resumir con media y percentiles.', 'Para comparar, restar semilla por semilla.', 'Imprimir y guardar la tabla.'],
      [('"""', [('from bandits.entorno', 'Usa las tres piezas del hito 1.')]),
       ('@dataclass', [('finales: np.ndarray', 'Dos arreglos con un número por semilla.'),
                       ('bajo, medio, alto', 'Los tres percentiles.'),
                       ('"al_mejor"', 'La parte de las impresiones que fue al brazo que termina siendo el mejor.')]),
       ('def muchas', [('entorno = Entorno', 'Misma semilla, mismo mundo para cualquier política.'),
                       ('al_final = int', 'Se mira la última fila: importa cuando el CTR cambia.'),
                       ('d = a.finales - b.finales', 'La resta pareada.'),
                       ('return media, media - 1.96', 'Si el intervalo no cruza 0, la diferencia no es solo suerte.')]),
       ('def tabla', [('columnas = list', 'Las columnas salen del primer resumen.'),
                      ('config.DATOS.mkdir', 'La carpeta se crea la primera vez.'),
                      ('escritor = csv.DictWriter', 'Un CSV para mirar en una planilla.')])]))
add(predict('ml07-p-semillas'))
add(try_('uv run bandits comparar', 'Tarda bastante más que <code>una</code>: son 150 corridas. Imprime una fila por política, la ruta del CSV y tres diferencias con su intervalo. Azar tiene que quedar cerca de 133 con un rango angosto. En las demás, compara la media con el p90.'))
add(errs([('PermissionError: [Errno 13] Permission denied', 'el CSV está abierto en una planilla de cálculo: ciérralo y repite.')]))

# ---------- paso 7
add(step('paso-contextual', 'Paso 7. El bandit contextual',
         step_map('contextual config', 'El vector <code>x</code> de cada impresión.', 'El arrepentimiento contra la mejor miniatura de <b>ese</b> contexto.', 'La política pasa de un número por brazo a un modelo por brazo.', '<a href="#ae-contextual">El contexto</a>', 'unos 40 min'), ''))
add(f'<p>LinUCB guarda por brazo un modelo lineal y su duda. Puntúa con <code>theta · x + alfa · sqrt(x · A⁻¹ · x)</code>: la predicción más un bono que es grande en las direcciones de <code>x</code> poco vistas. Es la variante «disjunta» que Li, Chu, Langford y Schapire propusieron en 2010 para las noticias de Yahoo {DOC}.</p>\n')
add(callout('def', 'Matemática de por medio: A, b y la inversa', '<p><code>A</code> empieza como la identidad y suma <code>x · xᵀ</code> en cada observación de ese brazo; <code>b</code> suma <code>clic · x</code>. El modelo es <code>theta = A⁻¹ · b</code>, una regresión lineal regularizada. Invertir <code>A</code> en cada paso es un desperdicio: la fórmula de Sherman-Morrison actualiza la inversa directamente.</p>'))
b = [t(20, 26, 'por cada brazo', 'dg-group')]
for i, (lab, sub, lay) in enumerate([('A⁻¹: 3 × 3', 'empieza en identidad', 'cache'), ('b: 3', 'clics por dirección', 'cache'), ('theta: 3', 'A⁻¹ · b', 'gpu')]):
    x = 20 + 250 * i
    b += [rect(x, 40, 200, 56, layer=lay), t(x + 100, 64, lab, 'dg-label', 'middle'), t(x + 100, 82, sub, 'dg-tiny dg-mono', 'middle')]
b += [t(20, 126, 'un paso a mano, con x = [1, 0] y un clic', 'dg-group'), t(20, 150, 'antes: A = identidad, puntaje = 0 + 1·1 = 1', 'dg-small dg-mono'),
      t(20, 172, 'después: A = diag(2, 1), theta = [0.5, 0], puntaje = 0.5 + sqrt(0.5) = 1.207', 'dg-small dg-mono')]
fig(32, 'fml0732', 'El estado de LinUCB y un paso', 'Por brazo se guardan la inversa de A, el vector b y de ellos sale theta. El ejemplo muestra que con x igual a 1, 0 y alfa 1, el puntaje pasa de 1 a 1.207 después de un clic.', 186, b,
    'Los números de <code>test_un_paso_de_linucb_a_mano</code>.')
add(why('Un modelo lineal por brazo, con un piso <code>epsilon</code> opcional.', 'Un Thompson por cada combinación de contexto: aquí son cuatro, con veinte variables serían más de un millón y ninguno juntaría datos.', 'El mundo real no es lineal. LinUCB converge a la mejor recta, que puede no ser la mejor respuesta.'))
add(W('bandits/contextual.py', 'El mundo con contexto, LinUCB y sus dos rivales.', 'La CLI y <code>registro.py</code>.', 'El contexto de cada impresión.', 'La curva de arrepentimiento.', 'contextual',
      ['Sortear el contexto y la suerte.', 'Pedir las probabilidades a la política y sortear el brazo.', 'Preguntar por el clic y aprender.', 'Restar lo elegido del mejor de ese contexto.'],
      [('"""', [('THETA =', 'Los pesos ocultos.'),
                ('return np.array([1.0', 'Sesgo, acción con probabilidad 0.5 y teléfono con 0.6.'),
                ('return THETA @ x', 'Un CTR por miniatura.')]),
       ('class LinUCB', [('self.inversa =', 'Una inversa por brazo, que empieza en la identidad.'),
                         ('theta = np.einsum', 'El modelo de cada brazo.'),
                         ('duda =', 'Cuánto no sabe cada brazo de este <code>x</code>.'),
                         ('p = np.full', 'El piso: con <code>epsilon</code> 0, todo al mayor puntaje.')]),
       ('def aprender', [('v = inv @ x', 'Sherman-Morrison.'),
                         ('self.b[brazo]', 'Solo aprende el brazo mostrado.')]),
       ('def correr_contextual', [('mundo =', 'El contexto y la suerte salen de un generador aparte: igual para todas las políticas.'),
                                  ('brazo = int(rng.choice', 'Se sortea según las probabilidades, las mismas que se anotan.'),
                                  ('anotar(t, x', 'El gancho del log del paso 8.'),
                                  ('perdida[t] =', 'La vara es el mejor de este contexto.')]),
       ('class SinContexto', [('self.rng =', 'Thompson con su propio azar.'),
                              ('sorteo =', 'No mira <code>x</code>.'),
                              ('p[np.argmax(sorteo)] = 1.0', 'Devuelve la elección ya sorteada: sirve para jugar, no para registrar.')]),
       ('class AlAzar', [('return np.full', 'El piso, con la misma interfaz.')])]))
add(predict('ml07-p-contextual'))
add(try_('uv run bandits contextual', 'Tres líneas. Azar tiene que rondar 190 (0.019 por impresión). Thompson sin contexto no puede bajar mucho de 100: es lo que se pierde con la mejor miniatura fija. LinUCB es el que puede quedar por debajo; anota por cuánto.'))
add(errs([("ModuleNotFoundError: No module named 'bandits.contextual'", 'falta el archivo <code>bandits/contextual.py</code>, o tiene otro nombre.')]))
add(done(['Las cinco políticas comparadas con 30 semillas y su CSV.', 'Un bandit que elige según quién mira.'],
         'uv run bandits comparar --semillas 5 --n 2000', 'Una tabla de cinco filas y tres diferencias, en menos tiempo que la corrida completa.'))

# ---------- hito 3
add(hito(3, 3, 60, 'Registrar y mirar el bucle', 'Un log con propensiones que permite evaluar otra política, y la simulación del catálogo que se concentra solo.',
         [('paso-registro', 'El log con propensión'), ('paso-bucle', 'El bucle de retroalimentación')]))

# ---------- paso 8
add(step('paso-registro', 'Paso 8. El log con propensión',
         step_map('registro log contextual', 'Las decisiones de LinUCB.', 'Un JSON por línea, y el informe de ingenuo, IPS y verdad.', 'El sistema deja datos que sirven después.', '<a href="#ae-propension">La propensión</a>', 'unos 30 min'), ''))
add('<p>El log se escribe con <code>epsilon</code> 0.1: LinUCB elige su favorito y, además, una parte al azar. Así cada brazo tiene probabilidad mayor que 0 en cada contexto, la condición para poder evaluar cualquier otra política. El favorito sale con 0.9333 y los otros con 0.0333.</p>\n')
b = [t(20, 26, 'una línea de decisiones.jsonl (ejemplo)', 'dg-group')]
campos = [('t', '41', 'cuándo'), ('politica', '"linucb-eps0.1"', 'quién decidió'), ('semilla', '0', 'para repetirlo'), ('contexto', '[1.0, 1.0, 0.0]', 'qué sabía'),
          ('brazo', '1', 'qué hizo'), ('propension', '0.9333', 'con qué probabilidad'), ('clic', '0', 'qué pasó')]
for i, (k, v, why_) in enumerate(campos):
    y = 40 + 30 * i
    b += [rect(20, y, 150, 24, 'dg-warnbox' if k == 'propension' else 'dg-box', rx=4), t(30, y + 16, k, 'dg-small dg-mono'),
          rect(174, y, 200, 24, rx=4), t(184, y + 16, v, 'dg-small dg-mono'), t(394, y + 16, why_, 'dg-small')]
fig(33, 'fml0733', 'La estructura de una fila del log', 'Siete campos: t, política, semilla, contexto, brazo, propensión y clic. La propensión va resaltada.', 256, b,
    'Seis columnas se podrían deducir o repetir. La resaltada, no.')
add(why('JSON Lines con la propensión calculada al decidir, y validación antes de usar el log.', 'Guardar solo lo mostrado y los clics, y reconstruir la probabilidad después: el estado de la política ya cambió.', 'Una propensión mal registrada no da error: da un número equivocado y creíble.'))
add(W('bandits/registro.py', 'Escribe el log y evalúa sobre él.', 'La CLI y <code>fallas.py</code>.', 'n, semilla y epsilon; después, el archivo.', 'JSONL y una tabla.', 'registro log',
      ['Correr LinUCB anotando cada decisión en una línea.', 'Al leer, exigir todos los campos y una propensión válida.', 'Ingenuo: promedio de los clics del brazo.', 'IPS: suma de clic / propensión sobre todas las filas.', 'Verdad: promediar el CTR real sobre muchos contextos.'],
      [('"""', [('CAMPOS =', 'El contrato del log.')]),
       ('def registrar', [('politica = LinUCB', 'Con piso de exploración.'),
                          ('def anotar', 'La función que el simulador llama en cada decisión.'),
                          ('f.write', 'Un objeto por línea.')]),
       ('def leer', [('return [json.loads', 'Todo a memoria: 50 000 filas entran sin problema.'),
                     ('faltan =', 'Primero, que estén los campos.'),
                     ('elif not 0 <', 'Una propensión 0 no se puede dividir y una mayor que 1 no existe.'),
                     ('clics = [f["clic"]', 'El promedio que cualquiera calcularía.')]),
       ('def ips', [('total = sum', 'Cada clic pesa el inverso de su probabilidad.'),
                    ('return total / len(filas)', 'Se divide por todas las filas, no solo por las del brazo.'),
                    ('return float(np.mean', 'La respuesta correcta, que solo existe en la simulación.')]),
       ('def informe', [('raise ValueError', 'Un log roto no se evalúa.'),
                        ('for brazo, nombre', 'Las tres columnas por miniatura.')])]))
add(predict('ml07-p-registro'))
add(try_('''uv run bandits registrar
head -n 3 datos/decisiones.jsonl
uv run bandits evaluar''', 'Las tres primeras líneas muestran los siete campos. <code>evaluar</code> imprime <code>50000 decisiones, 3 brazos</code> y la tabla. La columna <code>real</code> tiene que dar cerca de 0.046, 0.055 y 0.037, la fila «promedio» de la tabla de contextos. Compara cuál de las otras dos se le acerca.'))
add(errs([("FileNotFoundError: [Errno 2] No such file or directory", 'corre <code>uv run bandits registrar</code> antes de <code>evaluar</code>.'),
          ('ValueError: log inválido: fila 0: faltan propension', 'el archivo se escribió sin la columna; vuelve a generarlo.')]))

# ---------- paso 9
add(step('paso-bucle', 'Paso 9. El bucle de retroalimentación',
         step_map('bucle config', 'Veinte ítems idénticos.', 'Gini, la parte del top 3 y cuántos ítems llegan al 1&#8239;%.', 'Se mide el daño que el sistema se hace a sí mismo.', '<a href="#ae-bucle">El bucle</a>', 'unos 30 min'), ''))
add('<p>Tres formas de ordenar los mismos ítems. <code>clics</code>: por clics acumulados. <code>explorar</code>: lo mismo, con un 10&#8239;% de cada lugar entregado a un ítem al azar. <code>posicion</code>: con esa exploración, y además dividiendo los clics por las veces que de verdad se miró.</p>\n')
F(34, 'fml0734', 'Los tres modos del bucle', 'clics ordena por clics; explorar agrega un 10 por ciento de lugares al azar; posicion además ordena por clics divididos por miradas esperadas.',
  [('clics', 'sum(clics)'), ('explorar', '+ 10% al azar'), ('posicion', '(c+1)/(miradas+20)')], 'Cada modo agrega una defensa al anterior.', 'cache')
add('<p>La concentración se resume con el índice de <b>Gini</b>: 0 si todos reciben lo mismo y (n − 1) / n si uno se lleva todo. Con cuatro ítems y todo en uno, 0.75.</p>\n')
b = [t(20, 24, 'impresiones por ítem, ordenadas', 'dg-group')]
for k, (lab, vals) in enumerate([('Gini 0.00', [5, 5, 5, 5]), ('Gini 0.75', [0, 0, 0, 20])]):
    x0 = 40 + 360 * k
    for i, v in enumerate(vals):
        h = 4 + v * 4.5
        b.append(rect(x0 + 60 * i, 140 - h, 44, h, layer='client', rx=3))
        b.append(t(x0 + 60 * i + 22, 156, str(v), 'dg-tiny dg-mono', 'middle'))
    b.append(t(x0, 182, lab, 'dg-small'))
fig(35, 'fml0735', 'Gini en sus extremos', 'Cuatro ítems con 5 impresiones cada uno dan Gini 0. Tres con cero y uno con 20 dan 0.75.', 194, b,
    'Los dos casos de <code>test_gini_en_los_extremos</code>.')
add(why('Medir la distribución de impresiones, no solo el CTR.', 'Mirar solo los clics totales: con ítems iguales son casi los mismos, se concentren o no.', 'Corregir por posición con probabilidades de examen equivocadas cambia un sesgo por otro. Aquí se conocen; en producción se estiman.'))
add(W('bandits/bucle.py', 'Simula 30 000 sesiones con lista de cinco.', 'La CLI.', 'Un modo y una semilla.', 'Impresiones y clics por ítem.', 'bucle',
      ['Ordenar los veinte ítems según el modo.', 'Tomar cinco; con exploración, cambiar de a ratos un lugar por un ítem que no esté.', 'Cada lugar se mira con su probabilidad y, si se mira, recibe clic 5 de cada 100 veces.', 'Contar y repetir.'],
      [('"""', [('MODOS =', 'Los tres modos.'),
                ('return 1 / np.log2', 'La probabilidad de mirar cada lugar.'),
                ('pesos =', 'Gini con los valores ordenados, sin comparar todos los pares.')]),
       ('@dataclass', [('parte = self.impresiones', 'La fracción de cada ítem.'),
                       ('"top3"', 'Las tres medidas de concentración.'),
                       ('return (clics + 1)', 'El CTR corregido, con un previo para que un ítem nuevo no valga 0 ni 1.'),
                       ('return clics + desempate', 'Popularidad pura; el desempate decide al principio.')]),
       ('def simular', [('desempate =', 'La «suerte del primer día».'),
                        ]),
       ('for _ in range', [('orden = np.argsort', 'El ranking de esta sesión.'),
                        ('if candidato not in lista', 'La exploración no repite un ítem en la lista.'),
                        ('clics[lista] +=', 'Mirar y que guste: CTR por probabilidad de examen.')])]))
add(predict('ml07-p-bucle'))
add(try_('uv run bandits bucle', 'Tres líneas con <code>gini</code>, <code>top3</code> e <code>items_con_1pct</code>. Se espera que <code>clics</code> sea el más concentrado y <code>posicion</code> el menos. El widget de M47 muestra el mismo fenómeno con otro generador, así que tus números no van a coincidir con los suyos.'))
add(errs([('ValueError: modo desconocido: posición', 'el modo se escribe sin tilde: <code>posicion</code>.')]))
add(done(['Un log que permite preguntar «qué habría pasado».', 'Tres medidas de cuánto se concentra un catálogo.'],
         'uv run bandits evaluar\nuv run bandits bucle --semilla 1', 'La tabla de tres miniaturas y las tres líneas del bucle.'))
